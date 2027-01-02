"""Private panel across native placements, turn retirement and worker restarts."""

import asyncio
import secrets
from collections.abc import Awaitable
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta, tzinfo
from fractions import Fraction
from typing import Any, Literal
from uuid import UUID, uuid4, uuid7

import httpx2
import pytest
import pytest_asyncio
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from tests.integration.database.watch_support import (
    BASE,
    MIN,
    SPEC,
    Scenario,
    expire_after_sql,
    retire_stopped_watch,
)
from tests.integration.database.watch_support import scene as scene
from tests.integration.temporal.support.life_area import ensure_test_life_area

from dante.auth.contracts import Principal
from dante.context.service import DanteContextService
from dante.modules.chat import service
from dante.modules.chat.contracts import (
    ChatChange,
    ChatOutcomeQuery,
    ChatSend,
    LimitPart,
    ReadPart,
    WatchPart,
)
from dante.modules.chat.history import change, outcome
from dante.modules.temporal import availability
from dante.modules.temporal.activity import TemporalActivityApplication
from dante.modules.temporal.availability_guard import lock_roots
from dante.modules.temporal.schedule import (
    AbsoluteIntervalPlacement,
    DateSpanPlacement,
    TemporalScheduleApplication,
)
from dante.modules.watches.authority import Fence, Owner, WorkError
from dante.modules.watches.availability import Calendar, Profile, serve
from dante.modules.watches.commands import Control
from dante.modules.watches.panel import ContactFact, Panel, Sampling
from dante.modules.watches.runtime import WatchRuntime
from dante.modules.watches.worker import Worker, finish
from dante.platform.database.mappings.chat import ChatTurnRow as Turn
from dante.platform.database.mappings.watches import PrivateWatchRow as Watch
from dante.platform.database.mappings.watches import (
    WatchCheckRow as Check,
)
from dante.platform.database.mappings.watches import (
    WatchPublicationRow as Publication,
)
from dante.platform.http.problem import ProblemError
from dante.platform.observability import phases

pytestmark = [pytest.mark.postgres, pytest.mark.asyncio]
ASK = (
    "Controlla se oggi tra le 15 e le 18 ho 45 minuti consecutivi. "
    "Se ora non ci sono, ricontrolla e pubblica un solo avviso nel mio pannello "
    "prima delle 14. Non spostare niente."
)
IDLE = 100_000_000


@pytest_asyncio.fixture
async def home(scene: Scenario, monkeypatch: pytest.MonkeyPatch) -> Scenario:
    """Control the two application clocks, leaving PostgreSQL session access real."""

    class Clock:
        @classmethod
        def now(cls, tz: tzinfo | None = None) -> datetime:
            return scene.at.astimezone(tz)

    with scene.admin() as conn:
        conn.execute(
            "UPDATE dante.auth_session SET expires_at=%s WHERE auth_session_ref=%s",
            (BASE + timedelta(days=500), scene.ctx.principal.auth_session_ref),
        )
    monkeypatch.setattr(availability, "_now", scene.clock)
    monkeypatch.setattr(service, "datetime", Clock)
    return scene


async def block(s: Scenario, left: int, right: int) -> Any:
    return await TemporalActivityApplication(s.factory).create_activity_with_schedule(
        self_person_ref=s.ctx.self_person_ref,
        life_area_ref=ensure_test_life_area(s.db, s.ctx.self_person_ref),
        operation_id=f"panel:{uuid7()}",
        title="Private activity",
        placement=AbsoluteIntervalPlacement(SPEC.starts + left * MIN, SPEC.starts + right * MIN),
    )


async def prepare(s: Scenario, shape: str = "A") -> Any:
    if shape == "D":
        await block(s, -30, 30)
        await block(s, 10, 20)
        return await block(s, 75, 210)
    await block(s, 0, 30)
    await block(s, 120, 150)
    return await block(s, 60 if shape == "A" else 75, 90)


async def ask(s: Scenario, cadence: int | None = None, question: str = ASK) -> ChatOutcomeQuery:
    q = ChatSend(id=uuid4(), request=uuid4(), question=question)
    async with s.factory.begin() as db:
        r, job = await service.admit(
            db, s.ctx.principal, q, IDLE, identity=s.ctx, watch_cadence=cadence
        )
        assert not job
        assert not r.timeline_changed
        assert r.state == "completed"
    return ChatOutcomeQuery(id=q.id, request=q.request)


@pytest.mark.parametrize("drift", ["missing", "different", "stale"])
async def test_calendar_claim_needs_the_current_local_basis(
    home: Scenario,
    drift: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dante.modules.chat import availability as chat_availability
    from dante.modules.intelligence.contracts.context import BasisManifest

    await prepare(home)
    original = chat_availability._calendar_basis
    collected: list[BasisManifest] = []

    def damaged(*args: Any) -> BasisManifest | None:
        basis = original(*args)
        assert basis
        collected.append(basis)
        if drift == "missing":
            return None
        if drift == "different":
            return replace(basis, basis_id=uuid7())
        return replace(basis, basis_valid_at=BASE - MIN)

    monkeypatch.setattr(chat_availability, "_calendar_basis", damaged)
    q = await ask(home, 15)
    (basis,) = collected
    assert basis.basis_valid_at == BASE
    assert any(dep.startswith("coverage:") for dep in basis.dependency_refs)
    assert any(dep.startswith("span:") for dep in basis.dependency_refs)
    assert "Private activity" not in repr(basis)
    async with home.factory.begin() as db:
        history = await outcome(db, home.ctx.principal.account_ref, q)
        read, watch = history.parts
        assert isinstance(read, ReadPart)
        assert read.result == "UNKNOWN"
        assert isinstance(watch, WatchPart)
        assert watch.admission != "ACCEPTED"
        assert str(basis.basis_id) not in history.model_dump_json()
        assert await db.scalar(select(func.count()).select_from(Watch)) == 0
    assert not (await Access(home).panel.offers())[0]


@pytest.mark.parametrize("shape", ["A", "B", "D"])
async def test_native_answer_survives_refresh_without_creating_work(
    home: Scenario, shape: str
) -> None:
    await prepare(home, shape)
    q = await ask(home)
    home.at += timedelta(days=1)
    async with home.factory.begin() as db:
        history = await outcome(db, home.ctx.principal.account_ref, q)
        reading, watch = history.parts
        assert isinstance(reading, ReadPart)
        assert reading.as_of == BASE
        assert isinstance(watch, WatchPart)
        assert watch.current is None
        if shape == "A":
            assert reading.result == "NO_WINDOW"
            assert watch.admission == "REFUSED"
        else:
            assert reading.result == "WINDOW"
            assert watch.admission == "CONDITION_FALSE"
            assert reading.window
            assert reading.window.start == SPEC.starts + 30 * MIN
            assert reading.window.end == SPEC.starts + 75 * MIN
        assert not history.sync
        assert await db.scalar(select(func.count()).select_from(Watch)) == 0


ENABLED = Profile(
    15, 24, controls=True, admit=True, check=True, publish=True, expose=True, source="AVAILABLE"
)


@dataclass
class Access:
    scene: Scenario
    settings: Profile = ENABLED

    def current(self, owner: Owner, epoch: int) -> Fence | None:
        return self.scene.current(owner, epoch)

    def profile(self, fence: Fence, watch: UUID | None) -> Profile:
        assert fence == self.scene.fence
        return self.settings

    @property
    def panel(self) -> Panel:
        return Panel(self.scene.factory, self, self.scene.ctx, IDLE)

    @property
    def calendar(self) -> Calendar:
        return Calendar(self.scene.factory, self)


async def offer(s: Scenario) -> tuple[ChatOutcomeQuery, UUID]:
    q = await ask(s, 15)
    async with s.factory.begin() as db:
        history = await outcome(db, s.ctx.principal.account_ref, q)
        watch = history.parts[1]
        assert isinstance(watch, WatchPart)
        assert watch.admission == "UNRESOLVED"
        return q, watch.clause


async def open_slot(s: Scenario, item: Any) -> None:
    await TemporalScheduleApplication(s.factory).revise_schedule(
        self_person_ref=s.ctx.self_person_ref,
        operation_id=f"panel:{uuid7()}",
        schedule_ref=item.schedule.schedule_ref,
        expected_material_state_ref=item.schedule.material_state_ref,
        placement=AbsoluteIntervalPlacement(SPEC.starts + 75 * MIN, SPEC.starts + 90 * MIN),
    )


async def counts(s: Scenario) -> tuple[int, int, int]:
    async with s.factory.begin() as db:
        return (
            int(await db.scalar(select(func.count()).select_from(Watch)) or 0),
            int(await db.scalar(select(func.count()).select_from(Publication)) or 0),
            int(
                await db.scalar(
                    select(func.count()).select_from(Check).where(Check.state == "WINDOW")
                )
                or 0
            ),
        )


@pytest.mark.parametrize("shape", ["A", "B"])
async def test_calendar_geometry_controls_only_the_conditional_offer(
    home: Scenario, shape: str
) -> None:
    s = home
    access = Access(s)
    await prepare(s, shape)
    async with s.factory.begin() as db:
        initial = await lock_roots(db, s.ctx.self_person_ref)
    q = await ask(s, 15)
    panel = access.panel
    offers, cursor = await panel.offers()
    assert cursor is None
    async with s.factory.begin() as db:
        result = await outcome(db, s.ctx.principal.account_ref, q, authority=access)
        read, watch = result.parts
        assert isinstance(read, ReadPart)
        assert isinstance(watch, WatchPart)
        assert not watch.current
        assert read.as_of == BASE
        assert await lock_roots(db, s.ctx.self_person_ref) == initial
    assert await counts(s) == (0, 0, 0)
    if shape == "B":
        assert read.result == "WINDOW"
        assert read.window
        assert (read.window.start, read.window.end) == (
            SPEC.starts + 30 * MIN,
            SPEC.starts + 75 * MIN,
        )
        assert watch.admission == "CONDITION_FALSE"
        assert not offers
        return
    assert read.result == "NO_WINDOW"
    assert read.window is None
    assert watch.admission == "UNRESOLVED"
    (offer_item,) = offers
    assert offer_item.terms.cadence == 15
    assert offer_item.terms.minutes == 45
    assert offer_item.terms.deadline == SPEC.deadline
    assert watch.clause == offer_item.clause
    receipt = await panel.confirm(q, watch.clause)
    assert receipt.original == "ACCEPTED"
    assert receipt == await panel.confirm(q, watch.clause)
    assert await counts(s) == (1, 0, 0)
    async with s.factory.begin() as db:
        refreshed = await outcome(db, s.ctx.principal.account_ref, q, authority=access)
        reading, active = refreshed.parts
        assert reading == read
        assert isinstance(active, WatchPart)
        assert active.admission == "ACCEPTED"
        assert active.current
        assert active.current.ref == receipt.watch
        assert active.current.state == "ACTIVE"
        assert not active.current.card_ref
        assert await lock_roots(db, s.ctx.self_person_ref) == initial


@pytest.mark.parametrize(
    ("question", "expected", "message"),
    [
        (ASK + " Ma non attivare alcun avviso.", "NOT_REQUESTED", "L'avviso è inattivo."),
        (ASK.replace(" prima delle 14", ""), "UNRESOLVED", "Fino a che ora vuoi che ricontrolli?"),
    ],
)
async def test_independent_read_survives_withdrawal_or_missing_deadline(
    home: Scenario, question: str, expected: str, message: str
) -> None:
    s = home
    access = Access(s)
    await prepare(s)
    async with s.factory.begin() as db:
        initial = await lock_roots(db, s.ctx.self_person_ref)
    q = await ask(s, 15, question)
    async with s.factory.begin() as db:
        result = await outcome(db, s.ctx.principal.account_ref, q, authority=access)
        read, watch = result.parts
        assert isinstance(read, ReadPart)
        assert read.result == "NO_WINDOW"
        assert read.as_of == BASE
        assert isinstance(watch, WatchPart)
        assert watch.admission == expected
        assert not watch.current
        row = await db.get(Turn, result.turn)
        assert row
        assert row.answer
        assert message in row.answer
        assert "14:00" not in row.answer
        assert await lock_roots(db, s.ctx.self_person_ref) == initial
    assert await access.panel.offers() == ([], None)
    assert await counts(s) == (0, 0, 0)


@pytest.mark.parametrize(
    ("language", "question", "expected"),
    [
        (
            "it",
            "Controlla se oggi tra le 15 e le 18 ho uno spazio libero.",
            "Quanti minuti consecutivi ti servono?",
        ),
        (
            "en",
            "Check if today between 15 and 18 I have a free slot.",
            "How many consecutive minutes do you need?",
        ),
    ],
)
async def test_duration_after_quoted_example(
    home: Scenario,
    monkeypatch: pytest.MonkeyPatch,
    language: Literal["it", "en"],
    question: str,
    expected: str,
) -> None:
    from dante.modules.intelligence.application.dispatch import Resolution

    example = f"«{ASK}»"
    dialogues = []

    def answer_example(request: ChatSend, *_: object) -> Resolution:
        dialogues.append(request.question)
        return Resolution("native", "45 minuti")

    monkeypatch.setattr(service, "prepare", answer_example)
    async with home.factory.begin() as db:
        initial = await lock_roots(db, home.ctx.self_person_ref)
        quoted = ChatSend(id=uuid4(), request=uuid4(), question=example)
        first, job = await service.admit(
            db, home.ctx.principal, quoted, IDLE, identity=home.ctx, watch_cadence=15
        )
        assert not job
        assert first.turn
        assert not first.timeline_changed
        assert dialogues == [example]
        row = await db.get(Turn, first.turn)
        assert row
        assert row.availability_receipt is None
    direct = ChatSend(
        id=quoted.id,
        parent=first.turn,
        head=first.turn,
        request=uuid4(),
        question=question,
        language=language,
    )
    async with home.factory.begin() as db:
        result, job = await service.admit(
            db, home.ctx.principal, direct, IDLE, identity=home.ctx, watch_cadence=15
        )
        assert not job
        assert not result.timeline_changed
        assert result.state == "completed"
        assert dialogues == [example]
    async with home.factory.begin() as db:
        saved = await outcome(
            db,
            home.ctx.principal.account_ref,
            ChatOutcomeQuery(id=direct.id, request=direct.request),
        )
        (part,) = saved.parts
        assert isinstance(part, LimitPart)
        assert part.reason == "needs_input"
        row = await db.get(Turn, saved.turn)
        assert row
        assert row.answer == expected
        assert await lock_roots(db, home.ctx.self_person_ref) == initial
    assert await Access(home).panel.offers() == ([], None)
    assert await counts(home) == (0, 0, 0)


@pytest.mark.parametrize(
    ("month", "day", "offsets"),
    [
        (3, 28, ("+0100", "+0200")),
        (10, 31, ("+0200", "+0100")),
    ],
)
async def test_elapsed_window_survives_replay_across_clock_change(
    home: Scenario, month: int, day: int, offsets: tuple[str, str]
) -> None:
    start = datetime(2027, month, day, 0, 40, tzinfo=UTC)
    home.at = start - 300 * MIN
    await TemporalActivityApplication(home.factory).create_activity_with_schedule(
        self_person_ref=home.ctx.self_person_ref,
        life_area_ref=ensure_test_life_area(home.db, home.ctx.self_person_ref),
        operation_id=f"panel:{uuid7()}",
        title="Private activity",
        placement=AbsoluteIntervalPlacement(start - 120 * MIN, start),
    )
    async with home.factory.begin() as db:
        initial = await lock_roots(db, home.ctx.self_person_ref)
    for question in (
        "Controlla se domani tra le 1 e le 5 ho 45 minuti consecutivi.",
        "Check if I have 45 consecutive minutes tomorrow between 1 am and 5 am.",
    ):
        q = ChatSend(
            id=uuid4(),
            request=uuid4(),
            question=question,
            language="it" if question.startswith("Controlla") else "en",
        )
        turns = set()
        for _ in range(2):
            async with home.factory.begin() as db:
                result, job = await service.admit(
                    db, home.ctx.principal, q, IDLE, identity=home.ctx, watch_cadence=15
                )
                assert not job
                assert not result.timeline_changed
                assert result.state == "completed"
            async with home.factory.begin() as db:
                saved = await outcome(
                    db, home.ctx.principal.account_ref, ChatOutcomeQuery(id=q.id, request=q.request)
                )
                turns.add(saved.turn)
                (reading,) = saved.parts
                assert isinstance(reading, ReadPart)
                assert reading.result == "WINDOW"
                assert reading.window
                assert reading.window.start.astimezone(UTC) == start
                assert reading.window.end.astimezone(UTC) == start + 45 * MIN
                row = await db.get(Turn, saved.turn)
                assert row
                assert row.answer
                assert [v for v in row.answer.split() if v.startswith("+")] == list(offsets)
                assert await lock_roots(db, home.ctx.self_person_ref) == initial
        assert len(turns) == 1
    assert await counts(home) == (0, 0, 0)


@pytest.mark.parametrize(
    ("month", "days", "it", "en"),
    [
        (
            3,
            {2026: 29, 2027: 28},
            "Con il cambio dell\u2019ora, questo orario non esiste. Quale altro orario vuoi usare?",
            "The clock change skips this time. What other time would you like to use?",
        ),
        (
            10,
            {2026: 25, 2027: 31},
            "Con il cambio dell\u2019ora, questo orario si verifica due volte. Intendi la prima o la seconda?",
            "This time occurs twice when the clocks change. Do you mean the first or the second?",
        ),
    ],
)
@pytest.mark.parametrize("year", [2026, 2027])
async def test_clock_change_clarification(
    home: Scenario,
    year: int,
    month: int,
    days: dict[int, int],
    it: str,
    en: str,
) -> None:
    from dante.platform.time import local_day_utc_bounds

    day = days[year]
    occupied = datetime(year, month, day, 14, tzinfo=UTC)
    left, right = local_day_utc_bounds(occupied.date(), home.ctx.effective_zone_id)
    assert right - left == timedelta(hours=23 if month == 3 else 25)
    home.at = datetime(year, month, day, 0, 0, tzinfo=UTC) - 240 * MIN
    await TemporalActivityApplication(home.factory).create_activity_with_schedule(
        self_person_ref=home.ctx.self_person_ref,
        life_area_ref=ensure_test_life_area(home.db, home.ctx.self_person_ref),
        operation_id=f"panel:{uuid7()}",
        title="Private activity",
        placement=AbsoluteIntervalPlacement(occupied, occupied + 30 * MIN),
    )
    async with home.factory.begin() as db:
        initial = await lock_roots(db, home.ctx.self_person_ref)
    for question, expected in (
        (ASK.replace("oggi tra le 15 e le 18", "domani tra le 02:30 e le 05"), it),
        ("Check if tomorrow between 00:30 and 02:30 I have 45 minutes consecutive.", en),
        (
            ASK.replace("oggi", "domani")
            .replace("45 minuti", "180 minuti")
            .replace("prima delle 14", "prima delle 02:30"),
            it,
        ),
    ):
        q = ChatSend(
            id=uuid4(),
            request=uuid4(),
            question=question,
            language="it" if expected == it else "en",
        )
        async with home.factory.begin() as db:
            result, job = await service.admit(
                db, home.ctx.principal, q, IDLE, identity=home.ctx, watch_cadence=15
            )
            assert not job
            assert not result.timeline_changed
            assert result.state == "completed"
        async with home.factory.begin() as db:
            saved = await outcome(
                db, home.ctx.principal.account_ref, ChatOutcomeQuery(id=q.id, request=q.request)
            )
            row = await db.get(Turn, saved.turn)
            assert row
            assert row.answer
            if "prima delle 02:30" in question:
                reading, watch = saved.parts
                assert isinstance(reading, ReadPart)
                assert reading.result == "NO_WINDOW"
                assert isinstance(watch, WatchPart)
                assert watch.admission == "UNRESOLVED"
                assert watch.current is None
                assert row.answer.endswith(expected)
            else:
                (part,) = saved.parts
                assert isinstance(part, LimitPart)
                assert part.reason == "needs_input"
                assert row.answer == expected
            assert await lock_roots(db, home.ctx.self_person_ref) == initial
    assert await Access(home).panel.offers() == ([], None)
    assert await counts(home) == (0, 0, 0)


@pytest.mark.parametrize("conditional", [False, True])
async def test_incomplete_coverage_keeps_only_the_requested_branches(
    home: Scenario, conditional: bool
) -> None:
    s = home
    access = Access(s)
    await TemporalActivityApplication(s.factory).create_activity_with_schedule(
        self_person_ref=s.ctx.self_person_ref,
        life_area_ref=ensure_test_life_area(s.db, s.ctx.self_person_ref),
        operation_id="panel:incomplete",
        title="Day",
        placement=DateSpanPlacement(BASE.date(), BASE.date() + timedelta(days=1)),
    )
    q = await ask(s, 15, ASK if conditional else ASK.split(". ")[0] + ".")
    async with s.factory.begin() as db:
        history = await outcome(db, s.ctx.principal.account_ref, q, authority=access)
        read, *rest = history.parts
        assert isinstance(read, ReadPart)
        assert read.result == "UNKNOWN"
        assert not read.window
        if conditional:
            (watch,) = rest
            assert isinstance(watch, WatchPart)
            assert watch.admission == "UNRESOLVED"
            assert not watch.current
        else:
            assert not rest
        turn = await db.get(Turn, history.turn)
        assert turn
        assert turn.answer
        assert "Non riesco a verificare tutta la fascia" in turn.answer
    assert await access.panel.offers() == ([], None)
    assert await counts(s) == (0, 0, 0)


@pytest.mark.parametrize("known", [True, False])
async def test_window_discharges_only_the_resolved_condition(home: Scenario, known: bool) -> None:
    s = home
    access = Access(s)
    await prepare(s, "B")
    text = ASK.replace(" prima delle 14", "")
    q = await ask(s, 15, text if known else text.replace("Se ora", "Se domani"))
    async with s.factory.begin() as db:
        history = await outcome(db, s.ctx.principal.account_ref, q, authority=access)
        read, watch = history.parts
        assert isinstance(read, ReadPart)
        assert read.result == "WINDOW"
        assert read.window
        assert read.window.start == SPEC.starts + 30 * MIN
        assert read.window.end == SPEC.starts + 75 * MIN
        assert isinstance(watch, WatchPart)
        assert watch.admission == ("CONDITION_FALSE" if known else "UNRESOLVED")
        assert not watch.current
        turn = await db.get(Turn, history.turn)
        assert turn
        assert turn.answer
        assert "Fino a che ora" not in turn.answer
        assert ("In quale caso" in turn.answer) is not known
        assert ("lo spazio c'è già" in turn.answer) is known
    assert await access.panel.offers() == ([], None)
    assert await counts(s) == (0, 0, 0)


async def test_competing_deadlines_preserve_one_watch_and_one_publication(home: Scenario) -> None:
    s = home
    access = Access(s)
    middle = await prepare(s)
    q, clause = await offer(s)
    panel = access.panel
    initial = await panel.confirm(q, clause)
    # Noon in Rome. Both clients read revision 1 before either writes.
    commands = [
        (uuid7(), Control(initial.watch, initial.revision, BASE + offset * MIN))
        for offset in (60, 90)
    ]
    results = await asyncio.gather(
        *(panel.control(key, op) for key, op in commands), return_exceptions=True
    )
    conflicts = [i for i, result in enumerate(results) if isinstance(result, WorkError)]
    assert len(conflicts) == 1, results
    (lost,) = conflicts
    assert "revision_conflict" in str(results[lost])
    key, accepted = commands[1 - lost]
    receipt = await panel.control(key, accepted)
    assert receipt == results[1 - lost]
    assert receipt.original == "REVISED"
    assert receipt.watch == initial.watch
    assert receipt.revision == initial.revision + 1
    (live,) = await panel.inventory(active=True)
    assert live.ref == initial.watch
    assert live.deadline == accepted.deadline
    assert live.revision == receipt.revision
    assert await counts(s) == (1, 0, 0)
    await open_slot(s, middle)
    s.at = BASE + 15 * MIN
    lease = await s.acquire()
    assert lease
    sample = await access.calendar.observe(lease)
    assert await finish(s.factory, access, lease, sample, access.calendar) == "PUBLISHED"
    s.at += 15 * MIN
    assert not await s.acquire()
    assert await counts(s) == (1, 1, 1)
    assert (await panel.read(initial.watch)).deadline == accepted.deadline


@pytest.mark.parametrize("publish_first", [False, True])
async def test_stopping_generation_never_stops_a_confirmed_monitor(
    home: Scenario, monkeypatch: pytest.MonkeyPatch, publish_first: bool
) -> None:
    from dante.modules.intelligence.adapters.outbound.model import home as model

    s = home
    access = Access(s)
    panel = access.panel
    middle = await prepare(s)
    q, clause = await offer(s)
    receipt = await panel.confirm(q, clause)
    monkeypatch.setattr(model, "credential", lambda: "unused")
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    async with s.factory.begin() as db:
        admitted = await outcome(db, s.ctx.principal.account_ref, q, authority=access)
        follow = ChatSend(
            id=q.id,
            request=uuid7(),
            head=admitted.turn,
            parent=admitted.turn,
            question="Come si formano le nuvole?",
        )
        running, work = await service.admit(db, s.ctx.principal, follow, IDLE, identity=s.ctx)
        assert work
        assert running.state == "running"
    async with s.factory.begin() as db:
        stopped = await change(
            db, s.ctx.principal.account_ref, ChatChange(id=q.id, action="stop", turn=running.turn)
        )
        assert stopped.state == "stopped"
    async with s.factory.begin() as db:
        row = await db.get(Turn, running.turn)
        assert row
        assert row.status == "stopped"
    live = await panel.read(receipt.watch)
    assert live.state == "ACTIVE"
    assert live.revision == receipt.revision
    await open_slot(s, middle)
    s.at += 15 * MIN
    lease = await s.acquire()
    assert lease
    sample = await access.calendar.observe(lease)
    assert sample.state == "WINDOW"
    if publish_first:
        assert await finish(s.factory, access, lease, sample, access.calendar) == "PUBLISHED"
    stop = await panel.control(uuid7(), Control(live.ref, live.revision))
    if publish_first:
        assert stop.original == "ALREADY_TERMINAL"
        assert stop.current == "PUBLISHED"
        assert await counts(s) == (1, 1, 1)
    else:
        assert stop.current == "STOPPED"
        with pytest.raises(WorkError, match="lost_claim"):
            await finish(s.factory, access, lease, sample, access.calendar)
        assert await counts(s) == (1, 0, 0)
    assert (await panel.read(live.ref)).state == stop.current


async def test_card_visibility_rechecked_at_receipt_and_badge_delivery(
    home: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dante.modules.chat.access import require_interactive
    from dante.modules.watches import panel, receipts
    from dante.modules.watches.authority import authorized

    access = Access(home)
    middle = await prepare(home)
    q, clause = await offer(home)
    receipt = await access.panel.confirm(q, clause)
    await open_slot(home, middle)
    home.at += 15 * MIN
    claim = await home.acquire()
    assert claim
    sample = await access.calendar.observe(claim)
    assert await finish(home.factory, access, claim, sample, access.calendar) == "PUBLISHED"
    item = await access.panel.read(receipt.watch)
    assert item.card
    assert await access.panel.unread() == 1

    async def current(authority: Access | Scenario) -> UUID | None:
        async with home.factory.begin() as db:
            result = await outcome(db, home.ctx.principal.account_ref, q, authority=authority)
        read, watch = result.parts
        assert isinstance(read, ReadPart)
        assert read.result == "NO_WINDOW"
        assert isinstance(watch, WatchPart)
        assert watch.admission == "ACCEPTED"
        assert watch.current
        assert watch.current.ref == receipt.watch
        assert watch.current.state == "PUBLISHED"
        return watch.current.card_ref

    assert await current(access) == item.card.ref
    checks = 0

    async def withdraw_at_delivery(*args: Any, **kwargs: Any) -> datetime:
        nonlocal checks
        at = await authorized(*args, **kwargs)
        checks += 1
        if checks == 2:
            access.settings = replace(ENABLED, expose=False)
        return at

    with monkeypatch.context() as patch:
        patch.setattr(receipts, "authorized", withdraw_at_delivery)
        assert await current(access) is None
        assert checks == 2

    assert await current(home) is None
    for hidden in [
        replace(ENABLED, revoked=True),
        replace(ENABLED, source="REMOVED"),
        replace(ENABLED, expose=False),
    ]:
        access.settings = hidden
        assert await current(access) is None
        assert (await access.panel.read(receipt.watch)).card is None
        assert await access.panel.unread() == 0

    access.settings = ENABLED

    async def withdraw_after_lock(*args: Any, **kwargs: Any) -> Any:
        session = await require_interactive(*args, **kwargs)
        if kwargs.get("lock"):
            access.settings = replace(ENABLED, revoked=True)
        return session

    with monkeypatch.context() as patch:
        patch.setattr(panel, "require_interactive", withdraw_after_lock)
        assert await access.panel.unread() == 0
    assert access.settings.revoked
    access.settings = ENABLED
    load_item = Panel._item

    def withdraw_after_item(*args: Any, **kwargs: Any) -> Any:
        value = load_item(*args, **kwargs)
        access.settings = replace(ENABLED, expose=False)
        return value

    with monkeypatch.context() as patch:
        patch.setattr(Panel, "_item", withdraw_after_item)
        (hidden_item,) = await access.panel.inventory(section="notifications")
        assert hidden_item.card is None
        access.settings = ENABLED
        with pytest.raises(WorkError, match="missing"):
            await access.panel.opened(receipt.watch, item.card.ref)

    access.settings = ENABLED
    assert await current(access) == item.card.ref
    assert await access.panel.unread() == 1
    assert await counts(home) == (1, 1, 1)


@pytest.mark.parametrize("occupied_minutes", [30, 180])
async def test_publication_replaces_retained_empty_calendar_observation(
    home: Scenario, occupied_minutes: int
) -> None:
    access = Access(home)
    initial = await block(home, 0, 180)
    q, clause = await offer(home)
    receipt = await access.panel.confirm(q, clause)
    assert receipt.original == "ACCEPTED"
    await TemporalScheduleApplication(home.factory).unschedule(
        self_person_ref=home.ctx.self_person_ref,
        operation_id="panel:empty",
        schedule_ref=initial.schedule.schedule_ref,
        expected_material_state_ref=initial.schedule.material_state_ref,
    )
    home.at += 15 * MIN
    claim = await home.acquire()
    assert claim
    sample = await access.calendar.observe(claim)
    assert sample.state == "WINDOW"
    assert sample.start == SPEC.starts
    assert sample.end == SPEC.starts + 45 * MIN
    await block(home, 0, occupied_minutes)
    state = await finish(home.factory, access, claim, sample, access.calendar)
    if occupied_minutes == 180:
        assert state == "ACTIVE"
        assert await counts(home) == (1, 0, 0)
        assert not await access.panel.unread()
    else:
        assert state == "PUBLISHED"
        assert await counts(home) == (1, 1, 1)
        assert receipt.watch
        card = (await access.panel.read(receipt.watch)).card
        assert card
        assert card.window.start == SPEC.starts + occupied_minutes * MIN
        assert card.window.end == SPEC.starts + (occupied_minutes + 45) * MIN


async def test_two_observers_recheck_concurrent_insertion_then_publish_one_historical_card(
    home: Scenario,
) -> None:
    s = home
    access = Access(s)
    panel = access.panel
    middle = await prepare(s)
    q, clause = await offer(s)
    a, b = await asyncio.gather(panel.confirm(q, clause), panel.confirm(q, clause))
    assert a == b
    assert a.original == "ACCEPTED"
    await open_slot(s, middle)
    s.at += 15 * MIN
    claim = await s.acquire()
    assert claim
    sample = await access.calendar.observe(claim)
    assert sample.state == "WINDOW"
    inserted = await block(s, 50, 60)
    assert await finish(s.factory, access, claim, sample, access.calendar) == "ACTIVE"
    assert await counts(s) == (1, 0, 0)
    await TemporalScheduleApplication(s.factory).unschedule(
        self_person_ref=s.ctx.self_person_ref,
        operation_id="panel:release",
        schedule_ref=inserted.schedule.schedule_ref,
        expected_material_state_ref=inserted.schedule.material_state_ref,
    )
    s.at += 15 * MIN
    async with s.factory.begin() as db:
        before = await lock_roots(db, s.ctx.self_person_ref)
    old = await s.acquire()
    assert old
    stale = await access.calendar.observe(old)
    s.at += MIN
    leases = await asyncio.gather(s.acquire(), s.acquire())
    (new,) = [item for item in leases if item]
    published_signal = (phases.Axis.CONTACT, "published")
    initial = phases.snapshot()[0].get(published_signal, 0)
    with pytest.raises(WorkError, match="lost_claim"):
        await finish(s.factory, access, old, stale, access.calendar)
    assert phases.snapshot()[0].get(published_signal, 0) == initial
    valid = await access.calendar.observe(new)
    assert await finish(s.factory, access, new, valid, access.calendar) == "PUBLISHED"
    assert phases.snapshot()[0][published_signal] == initial + 1
    later = await panel.control(uuid4(), Control(a.watch, 1))
    assert later.current == "PUBLISHED"
    assert later.original == "ALREADY_TERMINAL"
    async with s.factory.begin() as db:
        assert await lock_roots(db, s.ctx.self_person_ref) == before
    await block(s, 50, 60)
    s.at = SPEC.deadline + MIN
    first, second = await asyncio.gather(panel.read(a.watch), panel.read(a.watch))
    assert first.card
    assert first.card == second.card
    from dante.modules.intelligence.application.automation import (
        Budget,
        Cause,
        History,
        Node,
        Rules,
        assess,
    )

    bound = Budget(2, 1, 2, 2, 2, 2, 2, 2, 2)
    rules = Rules(
        1, frozenset({"watch"}), (), frozenset({(Cause.USER_COMMAND, "watch")}), frozenset(), bound
    )
    path = History(
        a.watch,
        Cause.USER_COMMAND,
        (Node(a.watch, first.card.ref, None, "watch", "published"),),
        Budget(1, 0, 1, 1, 1, 0, 1, 0, 0),
        s.at + MIN,
        True,
        True,
    )
    with s.admin() as conn:

        def totals() -> tuple[int, ...]:
            row = conn.execute("""SELECT (SELECT count(*) FROM dante.chat_attempt),
                (SELECT count(*) FROM dante.watch_check),(SELECT count(*) FROM dante.watch_consumption),
                (SELECT count(*) FROM dante.watch_publication),(SELECT count(*) FROM dante.private_watch)""").fetchone()
            assert row
            return tuple(int(value) for value in row)

        before_reentry = totals()
        assert (
            assess(
                rules, rules, path, "watch", "published", Budget(1, 1, 1, 1, 1, 1, 1, 1, 1), s.at
            )
            == "RULE_REENTRY"
        )
        assert await panel.read(a.watch) == first
        assert totals() == before_reentry
    assert first.card.observed == BASE + 31 * MIN
    assert first.card.window.start == SPEC.starts + 30 * MIN
    assert first.card.window.end == SPEC.starts + 75 * MIN
    assert (await panel.refresh(a.watch)).status == "NO_WINDOW"
    assert await panel.read(a.watch) == first
    assert await counts(s) == (1, 1, 1)
    assert await panel.unread() == 1
    assert (await panel.inventory(section="notifications"))[0].card == first.card
    assert (await panel.inventory(section="history"))[0].card is None
    assert await panel.unread() == 1
    with pytest.raises(WorkError, match="missing"):
        await panel.opened(a.watch, uuid7())
    assert await panel.unread() == 1
    access.settings = replace(ENABLED, expose=False)
    assert await panel.unread() == 0
    with pytest.raises(WorkError, match="missing"):
        await panel.opened(a.watch, first.card.ref)
    access.settings = ENABLED
    opened = await asyncio.gather(
        panel.opened(a.watch, first.card.ref), panel.opened(a.watch, first.card.ref)
    )
    assert tuple(opened) == (s.at, s.at)
    s.at += MIN
    assert await panel.opened(a.watch, first.card.ref) == opened[0]
    assert await panel.unread() == 0
    assert (await panel.read(a.watch)).card == replace(first.card, opened=opened[0])
    access.settings = replace(access.settings, expose=False)
    assert (await panel.read(a.watch)).card is None


async def test_seven_due_positions_include_one_gap_and_no_observation_at_deadline(
    home: Scenario,
) -> None:
    s = home
    await prepare(s)
    access = Access(s)
    watch = await access.panel.confirm(*await offer(s))
    for minute in [15, 30, 60, 75, 90, 105, 120]:
        s.at = BASE + minute * MIN
        owner = await Worker.start(s.factory, access, s.fence)
        await owner.run_once(MIN, access.calendar)
    item = await access.panel.read(watch.watch)
    assert item.state == "EXPIRED"
    assert item.last_valid == BASE + 105 * MIN
    assert item.missed == 1
    reason = await access.panel.explain(watch.watch)
    assert reason is not None
    assert reason.contact is ContactFact.DEADLINE
    assert (reason.missed, reason.sampling) == (1, Sampling.INCOMPLETE)
    assert item.sampling is Sampling.INCOMPLETE
    assert item.following is None
    async with s.factory.begin() as db:
        checks = (await db.scalars(select(Check).order_by(Check.slot))).all()
        assert [c.due_at for c in checks] == [BASE + i * 15 * MIN for i in range(1, 8)]
        assert [c.slot for c in checks if c.state == "NO_WINDOW"] == [1, 2, 4, 5, 6, 7]
        assert checks[2].state == "GAP"
    assert await counts(s) == (1, 0, 0)


async def test_complete_sampling_only_attests_the_due_instant_checks(home: Scenario) -> None:
    await prepare(home)
    access = Access(home)
    watch = await access.panel.confirm(*await offer(home))
    worker = await Worker.start(home.factory, access, home.fence)
    for minute in range(15, 121, 15):
        home.at = BASE + minute * MIN
        await worker.run_once(MIN, access.calendar)
    item = await access.panel.read(watch.watch)
    assert item.state == "EXPIRED"
    reason = await access.panel.explain(watch.watch)
    assert reason is not None
    assert reason.contact is ContactFact.DEADLINE
    assert reason.sampling is Sampling.NO_MATCH_AT_CHECKS
    assert item.sampling is Sampling.NO_MATCH_AT_CHECKS
    assert (item.unknown, item.missed) == (0, 0)
    assert item.card is None


async def test_chat_deletion_preserves_independent_revision_and_stop_fences(home: Scenario) -> None:
    s = home
    middle = await prepare(s)
    access = Access(s)
    panel = access.panel
    q, clause = await offer(s)
    a = await panel.confirm(q, clause)

    from dante.modules.chat.history import withdrawn_basis
    from dante.modules.intelligence.application.estimates import (
        Cohort,
        Observation,
        Span,
        State,
        estimate,
    )
    from dante.modules.memory.api import MemoryQuery, page
    from dante.modules.memory.evidence import Evidence, surviving
    from dante.modules.memory.owner import apply
    from dante.modules.memory.rules import FieldChange, MemoryChange

    target = middle.activity.activity_ref
    async with s.factory.begin() as db:
        settings = await page(db, s.ctx, MemoryQuery(), BASE)
        preference = MemoryChange(
            request=uuid7(),
            expected=settings.revision,
            target=target,
            action="EDIT",
            zone=s.ctx.effective_zone_id,
            changes=(FieldChange(weekly=False, dimension="minutes", operation="SET", minutes=25),),
        )
        await apply(db, s.ctx, preference, BASE)

    async with s.factory.begin() as db:
        result = await outcome(db, s.ctx.principal.account_ref, q, authority=access)
        read, live = result.parts
        assert isinstance(live, WatchPart)
        assert live.current
        assert live.current.ref == a.watch
        assert isinstance(read, ReadPart)
        # AC08-R. Controlled observations, never a duration inferred from
        # the availability request. Only the first needs the chat as support.
        start = BASE - 180 * MIN
        cohort = Cohort(
            s.ctx.self_person_ref,
            target,
            uuid7(),
            uuid7(),
            uuid7(),
            s.ctx.effective_zone_id,
            Span(start, BASE),
        )
        roots = frozenset({result.turn})
        hypothesis = Evidence(result.turn, result.turn)

        def sample_row(at: datetime, minutes: int, basis: tuple[UUID, ...]) -> Observation:
            spans = (Span(at, at + minutes * MIN),)
            return Observation(
                uuid7(), 1, cohort, at, BASE, State.COMPLETE, "owner", basis, spans, spans
            )

        dependent = sample_row(start, 60, (uuid7(), result.turn))
        independent = sample_row(start + 90 * MIN, 30, (uuid7(),))
        rows = (dependent, independent)
        missing = await withdrawn_basis(db, s.ctx, q.id, roots)
        assert not missing
        assert surviving([hypothesis], roots - missing) == roots
        mixed = estimate(cohort, BASE, rows, withdrawn=missing)
        assert (mixed.observed, mixed.typical, mixed.active) == (2, Fraction(45), Fraction(90))
        await change(
            db,
            s.ctx.principal.account_ref,
            ChatChange(id=q.id, action="delete", revision=1, turn=result.turn),
        )
    async with s.factory.begin() as db:
        missing = await withdrawn_basis(db, s.ctx, q.id, roots)
        assert missing == roots
        assert not surviving([hypothesis], roots - missing)
        rebuilt = estimate(cohort, BASE, rows, withdrawn=missing)
        assert (rebuilt.observed, rebuilt.typical, rebuilt.active) == (
            1,
            Fraction(30),
            Fraction(30),
        )
        assert rebuilt.invalidators == ((independent.ref, 1, independent.basis),)
        after = await page(db, s.ctx, MemoryQuery(), BASE)
        (saved,) = after.entries
        assert saved.target == target
        assert saved.fields[0].minutes == 25
        assert saved.fields[0].effective
        retired = await db.get(Turn, result.turn)
        assert retired
        assert (retired.question, retired.answer, retired.availability_receipt) == ("", None, None)
        with pytest.raises(ProblemError, match="missing"):
            await outcome(db, s.ctx.principal.account_ref, q, authority=access)
    (visible,) = await panel.inventory(active=True)
    assert visible.ref == a.watch
    initial = await panel.explain(a.watch)
    assert initial is not None
    assert initial.contact is ContactFact.MONITORING
    assert initial.revision == 1
    await open_slot(s, middle)
    s.at = BASE + 15 * MIN
    lease = await s.acquire()
    assert lease
    sample = await access.calendar.observe(lease)
    key = uuid4()
    action = Control(a.watch, 1, BASE + 60 * MIN)
    edited = await panel.control(key, action)
    assert edited == await panel.control(key, action)
    with pytest.raises(WorkError, match="intent_conflict"):
        await panel.control(key, replace(action, deadline=BASE + 75 * MIN))
    with pytest.raises(WorkError, match="lost_claim"):
        await finish(s.factory, access, lease, sample, access.calendar)
    s.at += 15 * MIN
    new = await s.acquire()
    assert new
    sample = await access.calendar.observe(new)
    assert sample.state == "WINDOW"
    with pytest.raises(WorkError, match="revision_conflict"):
        await panel.control(uuid4(), Control(a.watch, 1))
    stop = await panel.control(uuid4(), Control(a.watch, 2))
    final = await panel.explain(a.watch)
    assert final is not None
    assert final.contact is ContactFact.STOPPED
    assert (final.revision, final.deadline) == (3, BASE + 60 * MIN)
    assert stop.current == "STOPPED"
    assert not await panel.inventory(active=True)
    with pytest.raises(WorkError, match="lost_claim"):
        await finish(s.factory, access, new, sample, access.calendar)
    assert await counts(s) == (1, 0, 0)


@pytest.mark.parametrize(
    ("change_kind", "expected"),
    [
        ("revoked", "REVOKED"),
        ("removed", "FAILED"),
        ("late", "EXPIRED"),
        ("publication", "ACTIVE"),
        ("unknown", "ACTIVE"),
    ],
)
async def test_last_gate_after_claim_prevents_forbidden_publication(
    home: Scenario, change_kind: str, expected: str
) -> None:
    s = home
    middle = await prepare(s)
    access = Access(s)
    receipt = await access.panel.confirm(*await offer(s))
    await open_slot(s, middle)
    s.at = SPEC.deadline - MIN
    claim = await s.acquire()
    assert claim
    sample = await access.calendar.observe(claim)
    assert sample.state == "WINDOW"
    if change_kind == "late":
        s.at = SPEC.deadline
    elif change_kind == "revoked":
        access.settings = replace(ENABLED, revoked=True)
    elif change_kind == "publication":
        access.settings = replace(ENABLED, publish=False)
    else:
        access.settings = replace(
            ENABLED, source="REMOVED" if change_kind == "removed" else "UNKNOWN"
        )
    assert await finish(s.factory, access, claim, sample, access.calendar) == expected
    item = await access.panel.read(receipt.watch)
    assert item.last_valid == BASE
    assert item.failure == ("SOURCE_REMOVED" if change_kind == "removed" else None)
    reason = await access.panel.explain(receipt.watch)
    assert reason is not None
    assert (
        reason.contact
        is {
            "revoked": ContactFact.REVOKED,
            "removed": ContactFact.SOURCE_REMOVED,
            "late": ContactFact.DEADLINE,
            "publication": ContactFact.MONITORING,
            "unknown": ContactFact.MONITORING,
        }[change_kind]
    )
    if expected == "ACTIVE":
        assert (reason.unknown, reason.sampling) == (1, Sampling.INCOMPLETE)
        assert item.unknown == 1
        assert item.impaired
    assert await counts(s) == (1, 0, 0)


@pytest.mark.parametrize("stopped", [False, True])
async def test_native_monitor_survives_only_its_authorized_restart(
    home: Scenario, stopped: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tests.integration.database.chat_delivery_support import clients_with_engine

    from dante.modules.watches.queue import PublicationBus

    s = home
    # Auth uses wall time. The calendar fixture simulates an independent business day.
    session_seconds = 3600 + max(0, int((s.at - datetime.now(UTC)).total_seconds()))
    middle = await prepare(s)
    access = Access(s)
    request = {"id": str(uuid4()), "request": str(uuid4())}
    runtime = WatchRuntime(access, (s.fence,))
    async with clients_with_engine(s, watches=runtime, session_seconds=session_seconds) as (
        first,
        second,
        _,
    ):
        assert runtime.profile(s.fence, None).ready
        sent = await first.post("chat/send", json={**request, "question": ASK})
        assert sent.status_code == 200
        outcome_response = await first.post("chat/outcome", json=request)
        assert outcome_response.status_code == 200
        read, watch = outcome_response.json()["parts"]
        assert read["result"] == "NO_WINDOW"
        assert watch["admission"] == "UNRESOLVED"
        consent = {**request, "clause": watch["clause"]}
        admitted = await first.post("notifications/confirm", json=consent)
        assert admitted.status_code == 200
        assert admitted.headers["cache-control"] == "no-store"
        receipt = admitted.json()
        assert receipt["current"] == "ACTIVE"
        assert (await first.delete("auth/session")).status_code == 204
        stop = {"ref": receipt["watch"], "revision": receipt["revision"], "request": str(uuid4())}
        assert (await first.post("notifications/stop", json=stop)).status_code == 401
        if stopped:
            reply = await second.post("notifications/stop", json=stop)
            assert reply.status_code == 200
            assert reply.json()["current"] == "STOPPED"
        assert (await second.delete("auth/session")).status_code == 204
    assert not runtime.profile(s.fence, None).ready
    # Retire the independent fixture session as well as both HTTP sessions.
    with s.admin() as conn:
        conn.execute(
            "UPDATE dante.auth_session SET revoked_at=clock_timestamp(),revocation_reason_code='logout' "
            "WHERE auth_session_ref=%s",
            (s.ctx.principal.auth_session_ref,),
        )
        assert conn.execute(
            "SELECT count(*) FROM dante.auth_session WHERE account_ref=%s AND revoked_at IS NULL",
            (s.ctx.principal.account_ref,),
        ).fetchone() == (0,)
    assert await counts(s) == (1, 0, 0)
    await open_slot(s, middle)
    s.at += 15 * MIN
    published = asyncio.Event()
    real_emit = PublicationBus.emit

    async def observe_publication(*args: Any, **kwargs: Any) -> Any:
        result = await real_emit(*args, **kwargs)
        published.set()
        return result

    monkeypatch.setattr(PublicationBus, "emit", observe_publication)
    restarted = WatchRuntime(access, (s.fence,), publications=PublicationBus(frozenset()))
    async with clients_with_engine(s, watches=restarted, session_seconds=session_seconds) as (
        reader,
        _,
        _engine,
    ):
        assert restarted.profile(s.fence, None).ready
        if not stopped:
            async with asyncio.timeout(10):
                await published.wait()
        replay = await reader.post("notifications/confirm", json=consent)
        assert replay.status_code == 200
        assert replay.json()["watch"] == receipt["watch"]
        assert replay.json()["current"] == ("STOPPED" if stopped else "PUBLISHED")
        badge = await reader.post("notifications/badge")
        assert badge.status_code == 200
        assert badge.headers["cache-control"] == "no-store"
        assert badge.json() == {"unread": 0 if stopped else 1}
        page = await reader.post("notifications/list", json={"section": "notifications"})
        assert page.status_code == 200
        assert [item["ref"] for item in page.json()["items"]] == (
            [] if stopped else [receipt["watch"]]
        )
    assert await counts(s) == ((1, 0, 0) if stopped else (1, 1, 1))


async def test_disabled_owner_blocks_a_ready_observation_and_future_claims(home: Scenario) -> None:
    s = home
    middle = await prepare(s)
    access = Access(s)
    await access.panel.confirm(*await offer(s))
    await open_slot(s, middle)
    s.at = BASE + 15 * MIN
    lease = await s.acquire()
    assert lease
    result = await access.calendar.observe(lease)
    assert result.state == "WINDOW"

    with s.admin() as conn:
        changed = conn.execute(
            "UPDATE dante.account SET status_code='disabled', disabled_at=clock_timestamp() "
            "WHERE account_ref=%s AND status_code='active'",
            (s.ctx.principal.account_ref,),
        )
        assert changed.rowcount == 1

    with pytest.raises(WorkError, match="owner_changed"):
        await finish(s.factory, access, lease, result, access.calendar)
    s.at += 15 * MIN
    with pytest.raises(WorkError, match="owner_changed"):
        await s.acquire()
    restarted = WatchRuntime(access, (s.fence,))
    async with restarted.running(s.factory):
        assert not restarted.profile(s.fence, None).ready
    assert await counts(s) == (1, 0, 0)


async def test_autonomous_server_recovers_after_logout_without_chat_session(home: Scenario) -> None:
    s = home
    middle = await prepare(s)
    access = Access(s)
    receipt = await access.panel.confirm(*await offer(s))
    s.at = BASE + 15 * MIN
    assert await s.acquire()
    await open_slot(s, middle)
    with s.admin() as conn:
        conn.execute(
            "UPDATE dante.auth_session SET revoked_at=clock_timestamp(),revocation_reason_code='logout' WHERE auth_session_ref=%s",
            (s.ctx.principal.auth_session_ref,),
        )
    with pytest.raises(ProblemError, match="session"):
        await access.panel.read(receipt.watch)
    with pytest.raises(ProblemError, match="session"):
        await ask(s, 15)
    with pytest.raises(ProblemError, match="session"):
        await access.panel.refresh(receipt.watch)
    assert await counts(s) == (1, 0, 0)
    s.at = BASE + 67 * MIN
    stop = asyncio.Event()
    runner = asyncio.create_task(
        serve(s.factory, access, s.fence, stop, lease=MIN, poll=timedelta(seconds=1))
    )
    try:
        async with asyncio.timeout(10):
            while await counts(s) != (1, 1, 1):
                if runner.done():
                    await runner
                await asyncio.sleep(0.05)
    finally:
        stop.set()
        await runner
    async with s.factory.begin() as db:
        gap = await db.scalar(select(Check).where(Check.state == "GAP"))
        assert gap
        assert gap.missed_through == 3
        assert await db.scalar(select(Publication.decided_at)) == s.at


async def test_confirmation_rechecks_source_capacity_and_live_terms(home: Scenario) -> None:
    s = home
    middle = await prepare(s)
    access = Access(s)
    q, clause = await offer(s)
    from dante.modules.watches.api import ConfirmWatch, confirm

    access.settings = replace(ENABLED, capacity=6)
    with pytest.raises(WorkError, match="capacity"):
        await access.panel.confirm(q, clause)
    with pytest.raises(ProblemError) as refused:
        await confirm(ConfirmWatch(id=q.id, request=q.request, clause=clause), access.panel)
    assert refused.value.status == 409
    assert refused.value.code == "watch.capacity"
    assert await counts(s) == (0, 0, 0)
    assert await access.panel.offers() == ([], None)
    assert not await access.panel.inventory()
    access.settings = replace(ENABLED, controls=False)
    with pytest.raises(WorkError, match="unavailable"):
        await access.panel.confirm(q, clause)
    access.settings = ENABLED
    await open_slot(s, middle)
    with pytest.raises(WorkError, match="condition_unverified"):
        await access.panel.confirm(q, clause)
    s.at = SPEC.deadline - 10 * MIN
    with pytest.raises(WorkError, match="unavailable"):
        await access.panel.confirm(q, clause)
    async with s.factory.begin() as db:
        original = await outcome(db, s.ctx.principal.account_ref, q)
        assert isinstance(original.parts[0], ReadPart)
        assert original.parts[0].result == "NO_WINDOW"
    assert await counts(s) == (0, 0, 0)


async def test_next_day_retry_recovers_stopped_watch_without_reinterpreting_today(
    home: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dante.modules.chat import availability as answers

    s = home
    middle = await prepare(s)
    access = Access(s)
    q, clause = await offer(s)
    panel = access.panel
    # The caller loses the response after commit. A second client stops the
    # only accepted watch, then changes the original calendar independently.
    await panel.confirm(q, clause)
    (accepted,) = await panel.inventory(active=True)
    await panel.control(uuid7(), Control(accepted.ref, accepted.revision))
    await open_slot(s, middle)
    s.at = BASE + timedelta(days=1)
    # The original authority proof expires after five hours. A renewed
    # attestation of the same history permits control reads, never new work.
    async with s.factory.begin() as db:
        with pytest.raises(ProblemError, match="unavailable"):
            await outcome(db, s.ctx.principal.account_ref, q, authority=access)
    s.fence = replace(s.fence, valid_until=s.at + 15 * MIN)

    async def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("A replay must not read today's calendar")

    def no_interpretation(*args: object, **kwargs: object) -> None:
        pytest.fail("A known request cannot start a second interpretation")

    monkeypatch.setattr(service, "prepare_intake", no_interpretation)
    monkeypatch.setattr(answers, "assess", forbidden)
    original = ChatSend(id=q.id, request=q.request, question=ASK)
    async with s.factory.begin() as db:
        replay, job = await service.admit(
            db, s.ctx.principal, original, IDLE, identity=s.ctx, watch_cadence=15
        )
        assert job is None
        restored = await outcome(db, s.ctx.principal.account_ref, q, authority=access)
        assert replay.turn == restored.turn
        reading, watch = restored.parts
        assert isinstance(reading, ReadPart)
        assert reading.as_of == BASE
        assert reading.result == "NO_WINDOW"
        assert isinstance(watch, WatchPart)
        assert watch.admission == "ACCEPTED"
        assert watch.current
        assert watch.current.ref == accepted.ref
        assert watch.current.state == "STOPPED"
        assert watch.current.deadline == SPEC.deadline
    for changed in (
        original.model_copy(update={"question": ASK.replace("45 minuti", "30 minuti")}),
        original.model_copy(update={"language": "en"}),
        original.model_copy(update={"view_zone_id": "Europe/London"}),
        original.model_copy(update={"presentation_ref": uuid7()}),
        original.model_copy(update={"head": uuid7()}),
    ):
        async with s.factory.begin() as db:
            with pytest.raises(ProblemError, match="conflict"):
                await service.admit(
                    db, s.ctx.principal, changed, IDLE, identity=s.ctx, watch_cadence=15
                )
    receipt = await panel.confirm(q, clause)
    assert receipt.watch == accepted.ref
    assert receipt.original == "ACCEPTED"
    assert receipt.current == "STOPPED"
    assert not await panel.inventory(active=True)
    assert await counts(s) == (1, 0, 0)
    async with s.factory.begin() as db:
        assert (
            await db.scalar(
                select(func.count()).select_from(Turn).where(Turn.request_ref == q.request)
            )
            == 1
        )


async def test_replay_after_stop_and_broken_source_cannot_create_new_work(home: Scenario) -> None:
    s = home
    await prepare(s)
    access = Access(s)
    q, clause = await offer(s)
    original = await access.panel.confirm(q, clause)
    await TemporalActivityApplication(s.factory).create_activity_with_schedule(
        self_person_ref=s.ctx.self_person_ref,
        life_area_ref=ensure_test_life_area(s.db, s.ctx.self_person_ref),
        operation_id="panel:unknown",
        title="Day",
        placement=DateSpanPlacement(BASE.date(), BASE.date() + timedelta(days=1)),
    )
    s.at += 15 * MIN
    w = await Worker.start(s.factory, access, s.fence)
    assert await w.run_once(MIN, access.calendar) == "ACTIVE"
    item = await access.panel.read(original.watch)
    assert item.unknown == 1
    assert item.sampling is Sampling.INCOMPLETE
    assert item.last_valid == BASE
    assert item.following == BASE + 30 * MIN
    again = await ask(s, 15)
    async with s.factory.begin() as db:
        partial = await outcome(db, s.ctx.principal.account_ref, again)
        result, watch = partial.parts
        assert isinstance(result, ReadPart)
        assert result.result == "UNKNOWN"
        assert isinstance(watch, WatchPart)
        assert watch.admission == "UNRESOLVED"
    with pytest.raises(WorkError, match="missing"):
        await access.panel.confirm(again, watch.clause)
    await access.panel.control(uuid4(), Control(item.ref, 1))
    s.at = SPEC.deadline + MIN
    assert await access.panel.confirm(q, clause) == replace(original, current="STOPPED")
    assert await counts(s) == (1, 0, 0)


async def _hidden_watch_http(s: Scenario, watch: UUID, card: UUID | None) -> None:
    async with monitor_client(s) as client:
        for section in ("monitoring", "notifications", "history"):
            page = await client.post("notifications/list", json={"section": section})
            assert page.status_code == 200
            assert page.json() == {
                "moves": [],
                "items": [],
                "offers": [],
                "more_moves": None,
                "more": None,
                "more_offers": None,
            }
        request = str(uuid4())
        for path, body in (
            ("list", {"section": "monitoring", "before": str(watch)}),
            ("list", {"section": "notifications", "before": str(watch)}),
            ("list", {"section": "history", "before": str(watch)}),
            ("stop", {"ref": str(watch), "request": request, "revision": 1}),
            ("refresh", {"ref": str(watch)}),
            ("open", {"ref": str(watch), "card": str(card or uuid7())}),
        ):
            absent = {**body, "before" if path == "list" else "ref": str(uuid7())}
            if path == "open":
                absent["card"] = str(uuid7())
            actual = await client.post(f"notifications/{path}", json=body)
            unknown = await client.post(f"notifications/{path}", json=absent)
            assert actual.status_code == unknown.status_code == 404
            visible, missing = actual.json(), unknown.json()
            first, second = UUID(visible.pop("request_id")), UUID(missing.pop("request_id"))
            assert first.version == second.version == 7
            assert first != second
            assert visible == missing
            assert str(watch) not in actual.text
            if card:
                assert str(card) not in actual.text
        assert (await client.post("notifications/badge")).json() == {"unread": 0}


async def test_foreign_account_cannot_discover_replay_or_stop_a_watch(home: Scenario) -> None:
    s = home
    middle = await prepare(s)
    access = Access(s)
    q, clause = await offer(s)
    receipt = await access.panel.confirm(q, clause)
    now = datetime.now(UTC)
    other = Principal(uuid7(), uuid7(), now, now)
    with s.admin() as conn:
        conn.execute(
            "INSERT INTO dante.account(account_ref,status_code,created_at) VALUES (%s,'active',%s)",
            (other.account_ref, now),
        )
        conn.execute(
            """INSERT INTO dante.auth_session(auth_session_ref,account_ref,secret_verifier,created_at,
            authenticated_at,recent_auth_at,last_user_activity_at,expires_at)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
            (
                other.auth_session_ref,
                other.account_ref,
                secrets.token_bytes(32),
                now,
                now,
                now,
                now,
                now + timedelta(days=1),
            ),
        )
    ctx = await DanteContextService(s.factory).resolve(principal=other, device_zone_id=SPEC.zone)
    foreign = replace(access.panel, ctx=ctx)
    assert not await foreign.inventory()
    for ref in (receipt.watch, uuid7()):
        with pytest.raises(WorkError, match=r"^missing$"):
            await foreign.read(ref)
        with pytest.raises(WorkError, match=r"^missing$"):
            await foreign.explain(ref)
        with pytest.raises(WorkError, match=r"^missing$"):
            await foreign.control(uuid4(), Control(ref, 1))
        with pytest.raises(WorkError, match=r"^missing$"):
            await foreign.inventory(before=ref)
    with pytest.raises(WorkError, match=r"^missing$"):
        await foreign.confirm(q, clause)
    outsider = replace(s, ctx=ctx)
    await _hidden_watch_http(outsider, receipt.watch, None)
    assert (await access.panel.read(receipt.watch)).state == "ACTIVE"
    await open_slot(s, middle)
    s.at += 15 * MIN
    claim = await s.acquire()
    assert claim
    sample = await access.calendar.observe(claim)
    assert await finish(s.factory, access, claim, sample, access.calendar) == "PUBLISHED"
    card = (await access.panel.read(receipt.watch)).card
    assert card
    await _hidden_watch_http(outsider, receipt.watch, card.ref)
    assert await access.panel.unread() == 1
    assert (await access.panel.read(receipt.watch)).card == card


async def test_late_initial_request_keeps_read_without_any_useful_periodic_check(
    home: Scenario,
) -> None:
    await prepare(home)
    home.at = SPEC.deadline - 10 * MIN
    q = await ask(home, 15)
    async with home.factory.begin() as db:
        history = await outcome(db, home.ctx.principal.account_ref, q)
        reading, watch = history.parts
        assert isinstance(reading, ReadPart)
        assert reading.result == "NO_WINDOW"
        assert isinstance(watch, WatchPart)
        assert watch.admission == "REFUSED"
    assert await counts(home) == (0, 0, 0)


async def test_late_restart_reads_once_then_keeps_original_grid(home: Scenario) -> None:
    s = home
    await prepare(s)
    access = Access(s)
    receipt = await access.panel.confirm(*await offer(s))
    s.at += 15 * MIN
    assert await s.acquire()
    s.at = BASE + 67 * MIN
    runner = await Worker.start(s.factory, access, s.fence)
    assert await runner.run_once(MIN, access.calendar) == "ACTIVE"
    assert await runner.run_once(MIN, access.calendar) is None
    item = await access.panel.read(receipt.watch)
    assert item.last_valid == s.at
    assert item.missed == 3
    assert item.following == BASE + 75 * MIN


async def test_global_confirmation_requires_live_worker_and_only_current_offer(
    home: Scenario,
) -> None:
    access = Access(home)
    runtime = WatchRuntime(access, (home.fence,))
    panel = replace(access.panel, policy=runtime)
    await prepare(home)
    assert await panel.cadence() is None
    async with runtime.running(home.factory):
        assert await panel.cadence() == 15
        q, clause = await offer(home)
        proposals, cursor = await panel.offers()
        assert cursor is None
        (proposal,) = proposals
        assert proposal.clause == clause
        assert proposal.terms.cadence == 15
        assert await counts(home) == (0, 0, 0)
        receipt = await panel.confirm(q, clause)
        assert await panel.offers() == ([], None)
        assert (await panel.inventory(section="monitoring"))[0].ref == receipt.watch
        assert not await panel.inventory(section="history")
    assert await panel.cadence() is None
    assert (await panel.read(receipt.watch)).impaired
    assert (await panel.control(uuid4(), Control(receipt.watch, 1))).current == "STOPPED"
    assert (await panel.inventory(section="history"))[0].ref == receipt.watch


async def test_deleted_unconfirmed_turn_never_becomes_a_monitor(home: Scenario) -> None:
    access = Access(home)
    await prepare(home)
    q, clause = await offer(home)
    async with home.factory.begin() as db:
        history = await outcome(db, home.ctx.principal.account_ref, q)
        await change(
            db,
            home.ctx.principal.account_ref,
            ChatChange(id=q.id, action="delete", revision=1, turn=history.turn),
        )
    assert await access.panel.offers() == ([], None)
    with pytest.raises(WorkError, match="missing"):
        await access.panel.confirm(q, clause)
    assert await counts(home) == (0, 0, 0)


@pytest.mark.parametrize(
    ("language", "question", "expected"),
    [
        ("it", "Controlla soltanto se puoi anche avvisarmi.", "Non posso attivare il controllo."),
        (
            "it",
            ASK.split(". ")[0] + ", solo se puoi avvisarmi.",
            "Non posso attivare il controllo.",
        ),
        (
            "en",
            "Check today between 3 pm and 6 pm for 45 minutes straight. Check only if you can also notify me.",
            "I cannot start monitoring.",
        ),
    ],
)
async def test_excluded_alert_prerequisite_never_opens_calendar_even_on_replay(
    home: Scenario,
    language: Literal["it", "en"],
    question: str,
    expected: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dante.modules.chat import availability as availability_chat

    def unexpected(*args: object, **kwargs: object) -> None:
        pytest.fail(
            "No private read, calendar query, or provider allowed for a failed prerequisite"
        )

    request = ChatSend(id=uuid4(), request=uuid4(), question=question, language=language)
    s = home
    await prepare(s)
    with monkeypatch.context() as blocked:
        blocked.setattr(availability_chat, "private_read", unexpected)
        blocked.setattr(availability_chat, "assess", unexpected)
        blocked.setattr(service, "prepare", unexpected)
        for cadence in (None, 15):
            async with s.factory.begin() as db:
                receipt, job = await service.admit(
                    db, s.ctx.principal, request, IDLE, identity=s.ctx, watch_cadence=cadence
                )
                assert not job
                assert not receipt.timeline_changed
                assert receipt.state == "completed"
            async with s.factory.begin() as db:
                saved = await outcome(
                    db,
                    s.ctx.principal.account_ref,
                    ChatOutcomeQuery(id=request.id, request=request.request),
                )
                (part,) = saved.parts
                assert isinstance(part, LimitPart)
                assert part.reason == "unavailable"
                assert saved.turn == receipt.turn
                row = await db.get(Turn, saved.turn)
                assert row
                assert row.answer == expected
    assert await Access(s).panel.offers() == ([], None)
    assert await counts(s) == (0, 0, 0)
    # A separate, unconditional read still succeeds under the same channel restriction.
    independent = await ask(s, None, ASK)
    async with s.factory.begin() as db:
        history = await outcome(db, s.ctx.principal.account_ref, independent)
        reading, watch = history.parts
        assert isinstance(reading, ReadPart)
        assert reading.result == "NO_WINDOW"
        assert isinstance(watch, WatchPart)
        assert watch.admission == "REFUSED"
        assert watch.current is None
    assert await counts(s) == (0, 0, 0)


async def test_inventory_query_cost_tracks_epochs_and_preserves_page_identity(
    home: Scenario,
) -> None:
    from sqlalchemy import event

    panel = Access(home).panel
    await prepare(home)
    refs = [(await panel.confirm(*await offer(home))).watch for _ in range(6)]
    engine = home.factory.kw["bind"].sync_engine
    count = 0

    def observe(*args: Any) -> None:
        nonlocal count
        count += 1

    event.listen(engine, "before_cursor_execute", observe)
    try:
        one = await panel.inventory(active=True, limit=1)
        single = count
        count = 0
        all_items = await panel.inventory(section="monitoring", limit=len(refs))
        page = count
    finally:
        event.remove(engine, "before_cursor_execute", observe)
    # One owner and epoch. Technical statement counts must stay independent of page size.
    assert one == all_items[:1]
    assert [i.ref for i in all_items] == sorted(refs, reverse=True)
    for i in all_items:
        assert i == await panel.read(i.ref)
    assert await panel.inventory(before=one[0].ref, active=True) == all_items[1:]
    assert 0 < page == single


@pytest.mark.parametrize("end", ["expired", "revised", "late"])
async def test_overlapping_reservations_cover_each_elapsed_position_once(
    home: Scenario, end: str
) -> None:
    from dante.modules.watches.queue import Ceiling, Signal, consume
    from dante.modules.watches.worker import Observation

    panel = Access(home).panel
    mandate = replace(SPEC, nodes=24, units=24, exams=24)
    watch = (await home.submit(await home.envelope(mandate), mandate)).watch
    for slot in (2, 4):
        async with home.factory.begin() as db:
            reservation = await consume(
                db, home, home.fence, Signal(watch, uuid7(), 1, slot, 1), live=Ceiling(24, 24)
            )
            assert reservation.result == "RESERVED"
    initial = await panel.read(watch)
    if end == "expired":
        home.at = SPEC.deadline
        assert await home.acquire() is None
        expected, following = 7, None
    else:
        home.at = BASE + 61 * MIN
        if end == "revised":
            await panel.control(uuid7(), Control(watch, 1, BASE + 110 * MIN))
            expected = 4
        else:
            claim = await home.acquire()
            assert claim
            assert (
                await finish(home.factory, home, claim, Observation("NO_WINDOW", home.at), home)
                == "ACTIVE"
            )
            expected = 3
        following = BASE + 75 * MIN
    item = await panel.read(watch)
    assert (item.missed, item.following, initial.following) == (
        expected,
        following,
        BASE + 15 * MIN,
    )
    assert (await panel.inventory())[0] == item
    assert item.last_valid == (home.at if end == "late" else BASE)
    assert not item.card


@pytest.mark.parametrize("damage", ["decision", "deadline", "duration", "future"])
async def test_crossed_fence_on_an_earlier_revision_blocks_replay_and_inventory(
    home: Scenario,
    damage: str,
) -> None:
    from dante.modules.watches.recovery import preflight

    panel = Access(home).panel
    key = await home.envelope()
    issued = await home.submit(key)
    for revision, minutes in enumerate((90, 75), 1):
        await panel.control(uuid7(), Control(issued.watch, revision, BASE + minutes * MIN))
    assert (await panel.read(issued.watch)).revision == 3
    # Inconsistent disposable restore. Runtime cannot update immutable history.
    with home.admin() as conn:
        if damage == "decision":
            conn.execute(
                "UPDATE dante.watch_revision SET decision='STOPPED' WHERE watch_ref=%s AND revision=2",
                (issued.watch,),
            )
        elif damage == "deadline":
            conn.execute(
                "UPDATE dante.watch_revision SET deadline=deadline - interval '1 minute' WHERE watch_ref=%s AND revision=2",
                (issued.watch,),
            )
        elif damage == "duration":
            conn.execute(
                "UPDATE dante.private_watch SET duration_seconds=duration_seconds-60 WHERE watch_ref=%s",
                (issued.watch,),
            )
        else:
            conn.execute(
                "UPDATE dante.watch_revision SET recorded_at=recorded_at + interval '1 minute' WHERE watch_ref=%s AND revision=3",
                (issued.watch,),
            )
    with pytest.raises(WorkError, match="unproven"):
        await home.submit(key)
    with pytest.raises(WorkError, match="unproven"):
        await panel.read(issued.watch)
    with pytest.raises(WorkError, match="unproven"):
        await panel.inventory()
    with pytest.raises(WorkError, match="unproven"):
        async with home.factory.begin() as db:
            await preflight(db, home, home.fence)
    assert await counts(home) == (1, 0, 0)


@pytest.mark.parametrize("language", ["it", "en"])
async def test_excess_duration_never_offers_monitoring(
    home: Scenario, language: Literal["it", "en"]
) -> None:
    if language == "it":
        question = ASK.replace("45 minuti", "181 minuti")
        expected = "La durata richiesta supera la fascia indicata."
    else:
        question = "Check tomorrow between 14:02 and 14:45 for 44 consecutive minutes."
        expected = "The requested duration exceeds the specified time window."
    q = ChatSend(id=uuid4(), request=uuid4(), question=question, language=language)
    async with home.factory.begin() as db:
        initial = await lock_roots(db, home.ctx.self_person_ref)
        result, job = await service.admit(
            db, home.ctx.principal, q, IDLE, identity=home.ctx, watch_cadence=15
        )
        assert not job
        assert not result.timeline_changed
        assert result.state == "completed"
    async with home.factory.begin() as db:
        saved = await outcome(
            db, home.ctx.principal.account_ref, ChatOutcomeQuery(id=q.id, request=q.request)
        )
        row = await db.get(Turn, saved.turn)
        assert row
        assert row.answer == expected
        (part,) = saved.parts
        assert isinstance(part, LimitPart)
        assert part.reason == "needs_input"
        assert await lock_roots(db, home.ctx.self_person_ref) == initial
    assert await Access(home).panel.offers() == ([], None)
    assert await counts(home) == (0, 0, 0)


async def test_inventory_cursor_requires_the_same_scope_and_orders_by_anchor(
    home: Scenario,
) -> None:
    panel = Access(home).panel
    refs = []
    # UUID allocation need not reflect the primary clock across processes.
    for offset in (2, 1, 1):
        home.at = BASE + offset * MIN
        home.origin = replace(home.origin, clause=uuid7())
        refs.append((await home.submit(await home.envelope())).watch)
    home.at = BASE + 3 * MIN
    page = await panel.inventory(section="monitoring", limit=2)
    assert [item.ref for item in page] == [refs[0], max(refs[1:])]
    (last,) = await panel.inventory(active=True, before=page[-1].ref)
    assert last.ref == min(refs[1:])
    assert not await panel.inventory(active=True, before=last.ref)
    for section in ("history", "notifications"):
        with pytest.raises(WorkError, match="missing"):
            await panel.inventory(section=section, before=last.ref)


async def test_inventory_rejects_terminal_without_publication(home: Scenario) -> None:
    await home.submit(await home.envelope())
    home.at += 15 * MIN
    claim = await home.acquire()
    assert claim
    assert await finish(home.factory, Access(home), claim, home.window(), home) == "PUBLISHED"
    with home.admin() as conn:
        conn.execute("DELETE FROM dante.watch_publication")
    for section in ("history", "notifications", None):
        with pytest.raises(WorkError, match="unproven_terminal"):
            await Access(home).panel.inventory(section=section)


async def test_badge_uses_openings_committed_during_owner_wait(
    home: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dante.modules.watches import panel
    from dante.modules.watches.authority import lock_owner

    access = Access(home)
    receipt = await home.submit(await home.envelope())
    home.at += 15 * MIN
    claim = await home.acquire()
    assert claim
    assert await finish(home.factory, Access(home), claim, home.window(), home) == "PUBLISHED"
    card = (await access.panel.read(receipt.watch)).card
    assert card
    assert await access.panel.unread() == 1
    original = lock_owner
    opened = False

    async def open_first(db: AsyncSession, owner: Owner) -> None:
        nonlocal opened
        if not opened:
            opened = True
            await access.panel.opened(receipt.watch, card.ref)
        await original(db, owner)

    monkeypatch.setattr(panel, "lock_owner", open_first)
    assert await access.panel.unread() == 0
    assert opened


async def test_recovery_checks_the_final_partial_batch_and_inventory(home: Scenario) -> None:
    from dante.modules.watches.recovery import preflight

    panel = Access(home).panel
    refs = set()
    for _ in range(65):
        home.origin = replace(home.origin, clause=uuid7())
        refs.add((await home.submit(await home.envelope())).watch)
    assert len(refs) == 65
    async with home.factory.begin() as db:
        assert await preflight(db, home, home.fence) == len(refs)
    assert {i.ref for i in await panel.inventory(limit=100)} == refs
    with home.admin() as conn:
        conn.execute(
            "UPDATE dante.watch_revision SET recorded_at=recorded_at + interval '1 second' WHERE watch_ref=%s",
            (max(refs),),
        )
    with pytest.raises(WorkError, match="unproven_watch"):
        async with home.factory.begin() as db:
            await preflight(db, home, home.fence)
    with pytest.raises(WorkError, match="unproven_watch"):
        await panel.inventory(limit=100)


@pytest.mark.parametrize(
    ("locale", "question", "amount", "minutes"),
    [
        ("it", "Controlla se domani dalle 15 alle 18 ho uno spazio libero.", "53", 53),
        (
            "en",
            "Check if tomorrow from 3pm to 6pm I have a free slot.",
            "one hour and 7 minutes",
            67,
        ),
        ("it", "Mi trovi un intervallo libero domani 15:00-18:00?", "un'ora e mezza", 90),
        ("en", "Tomorrow find me a free window between 3 pm and 6 pm.", "42 minutes.", 42),
    ],
)
async def test_duration_reply_uses_current_calendar_on_original_day(
    home: Scenario,
    monkeypatch: pytest.MonkeyPatch,
    locale: Literal["it", "en"],
    question: str,
    amount: str,
    minutes: int,
) -> None:
    from unittest.mock import AsyncMock

    from dante.modules.chat import availability as reads

    calls = AsyncMock(wraps=availability.assess)
    monkeypatch.setattr(reads, "assess", calls)
    home.at = BASE - timedelta(days=1)
    first = ChatSend(id=uuid4(), request=uuid4(), question=question, language=locale)
    async with home.factory.begin() as db:
        initial, job = await service.admit(
            db, home.ctx.principal, first, IDLE, identity=home.ctx, watch_cadence=15
        )
        assert not job
        row = await db.get(Turn, initial.turn)
        assert row
        assert row.answer == (
            "Quanti minuti consecutivi ti servono?"
            if locale == "it"
            else "How many consecutive minutes do you need?"
        )
    calls.assert_not_awaited()
    home.at = BASE
    await block(home, 0, 27)
    reply = ChatSend(
        id=first.id,
        request=uuid4(),
        head=initial.turn,
        parent=initial.turn,
        question=amount,
        language=locale,
    )
    turns = set()
    for _ in range(2):
        async with home.factory.begin() as db:
            result, job = await service.admit(
                db, home.ctx.principal, reply, IDLE, identity=home.ctx, watch_cadence=15
            )
            assert not job
            assert not result.timeline_changed
            assert result.state == "completed"
            turns.add(result.turn)
        async with home.factory.begin() as db:
            saved = await outcome(
                db,
                home.ctx.principal.account_ref,
                ChatOutcomeQuery(id=reply.id, request=reply.request),
            )
            (part,) = saved.parts
            assert isinstance(part, ReadPart)
            assert part.window
            assert part.window.start == SPEC.starts + 27 * MIN
            assert part.window.end == part.window.start + minutes * MIN
            stored = await db.get(Turn, result.turn)
            assert stored
            assert stored.question == amount
            assert stored.charge == 0
    assert len(turns) == 1
    calls.assert_awaited_once()
    assert await counts(home) == (0, 0, 0)


async def test_duration_reply_qualified_or_overlong_never_reads_or_delegates(
    home: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from unittest.mock import AsyncMock

    from dante.modules.chat import availability as reads

    calls = AsyncMock(wraps=availability.assess)
    monkeypatch.setattr(reads, "assess", calls)
    for value in ("61 minuti", "30 minuti in totale", "20 or 40 minutes", "25 minutes if possible"):
        first = ChatSend(
            id=uuid4(),
            request=uuid4(),
            question="Domani trovami uno spazio libero dalle 15 alle 16.",
        )
        async with home.factory.begin() as db:
            initial, job = await service.admit(
                db, home.ctx.principal, first, IDLE, identity=home.ctx, watch_cadence=15
            )
            assert not job
        reply = ChatSend(
            id=first.id, request=uuid4(), head=initial.turn, parent=initial.turn, question=value
        )
        async with home.factory.begin() as db:
            result, job = await service.admit(
                db, home.ctx.principal, reply, IDLE, identity=home.ctx, watch_cadence=15
            )
            assert not job
            assert not result.timeline_changed
            row = await db.get(Turn, result.turn)
            assert row
            assert not row.charge
            assert row.availability_receipt
            detail = reads.Historical.load(row.availability_receipt)
            assert not detail.offer
            assert isinstance(detail.reading, LimitPart)
            if value.startswith("61"):
                assert row.answer == "La durata richiesta supera la fascia indicata."
    calls.assert_not_awaited()
    assert await counts(home) == (0, 0, 0)


@pytest.mark.parametrize(
    ("month", "question", "answers", "start"),
    [
        (
            10,
            "Controlla se domani dalle 02:15 alle 04:00 ho 30 minuti liberi.",
            ("La prima.",),
            "00:15",
        ),
        (
            10,
            "Check if tomorrow from 02:15 to 04:00 I have 30 free minutes.",
            ("The second",),
            "01:15",
        ),
        (
            3,
            "Controlla se domani dalle 02:15 alle 04:00 ho 30 minuti liberi.",
            ("Alle 03:10",),
            "01:10",
        ),
        (3, "Check if tomorrow from 01:00 to 02:15 I have 30 free minutes.", ("3:15 am",), "00:00"),
        (10, "Domani 02:15-04:00 mi trovi uno spazio libero?", ("30", "la seconda"), "01:15"),
    ],
)
async def test_clock_reply_completes_only_the_current_question(
    home: Scenario,
    monkeypatch: pytest.MonkeyPatch,
    month: int,
    question: str,
    answers: tuple[str, ...],
    start: str,
) -> None:
    from unittest.mock import AsyncMock

    from dante.modules.chat import availability as reads

    calls = AsyncMock(wraps=availability.assess)
    monkeypatch.setattr(reads, "assess", calls)
    transition = datetime(2027, month, 31 if month == 10 else 28, tzinfo=UTC)
    home.at = transition - 240 * MIN
    chat = uuid4()
    head = None
    for value in (question, *answers):
        cmd = ChatSend(
            id=chat,
            request=uuid4(),
            head=head,
            parent=head,
            question=value,
            language="en" if question.startswith("Check") else "it",
        )
        for _ in range(2):
            async with home.factory.begin() as db:
                result, job = await service.admit(
                    db, home.ctx.principal, cmd, IDLE, identity=home.ctx, watch_cadence=15
                )
                assert not job
                assert not result.timeline_changed
                assert result.state == "completed"
                row = await db.get(Turn, result.turn)
                assert row
                assert row.availability_receipt
                assert row.charge == 0
                detail = reads.Historical.load(row.availability_receipt)
                assert not detail.offer
                if value != answers[-1]:
                    assert isinstance(detail.reading, LimitPart)
                    calls.assert_not_awaited()
                else:
                    assert isinstance(detail.reading, ReadPart)
                    assert detail.reading.window
                    hour, minute = map(int, start.split(":"))
                    instant = transition + timedelta(hours=hour, minutes=minute)
                    assert detail.reading.window.start.astimezone(UTC) == instant
                    assert detail.reading.window.end.astimezone(UTC) == instant + 30 * MIN
        head = result.turn
        home.at += MIN
    calls.assert_awaited_once()
    assert await counts(home) == (0, 0, 0)


@pytest.mark.parametrize(
    ("month", "answer", "delta"), [(10, "la prima", 30), (10, "la seconda", 90), (3, "03:10", 70)]
)
async def test_clock_reply_rechecks_watch_without_activating_it(
    home: Scenario, month: int, answer: str, delta: int
) -> None:
    from dante.modules.chat import availability as reads

    transition = datetime(2027, month, 31 if month == 10 else 28, tzinfo=UTC)
    home.at = transition - 240 * MIN
    await TemporalActivityApplication(home.factory).create_activity_with_schedule(
        self_person_ref=home.ctx.self_person_ref,
        life_area_ref=ensure_test_life_area(home.db, home.ctx.self_person_ref),
        operation_id=f"panel:{uuid7()}",
        title="Private activity",
        placement=AbsoluteIntervalPlacement(
            transition + 14 * 60 * MIN, transition + (14 * 60 + 30) * MIN
        ),
    )
    question = (
        ASK.replace("oggi", "domani")
        .replace("45 minuti", "180 minuti")
        .replace("prima delle 14", "prima delle 02:30")
    )
    first = ChatSend(id=uuid4(), request=uuid4(), question=question)
    async with home.factory.begin() as db:
        initial, job = await service.admit(
            db, home.ctx.principal, first, IDLE, identity=home.ctx, watch_cadence=15
        )
        assert not job
        row = await db.get(Turn, initial.turn)
        assert row
        assert row.availability_receipt
        detail = reads.Historical.load(row.availability_receipt)
        assert not detail.offer
        assert detail.conditional
        assert detail.conditional.admission == "UNRESOLVED"
    home.at += 5 * MIN
    cmd = ChatSend(
        id=first.id, request=uuid4(), parent=initial.turn, head=initial.turn, question=answer
    )
    async with home.factory.begin() as db:
        result, job = await service.admit(
            db, home.ctx.principal, cmd, IDLE, identity=home.ctx, watch_cadence=15
        )
        assert not job
        row = await db.get(Turn, result.turn)
        assert row
        assert row.availability_receipt
        detail = reads.Historical.load(row.availability_receipt)
        assert detail.offer
        assert detail.offer.deadline.astimezone(UTC) == transition + delta * MIN
        assert detail.offer.cadence == 15
    assert await counts(home) == (0, 0, 0)


async def test_clock_reply_chain_keeps_deadline_separate_from_window(home: Scenario) -> None:
    from dante.modules.chat import availability as reads

    transition = datetime(2027, 10, 31, tzinfo=UTC)
    home.at = transition - 240 * MIN
    await TemporalActivityApplication(home.factory).create_activity_with_schedule(
        self_person_ref=home.ctx.self_person_ref,
        life_area_ref=ensure_test_life_area(home.db, home.ctx.self_person_ref),
        operation_id=f"panel:{uuid7()}",
        title="Private activity",
        placement=AbsoluteIntervalPlacement(transition + 100 * MIN, transition + 190 * MIN),
    )
    root = ASK.replace(
        "oggi tra le 15 e le 18 ho 45 minuti consecutivi",
        "domani dalle 02:30 alle 04:00 ho uno spazio libero",
    ).replace("prima delle 14", "prima delle 02:15")
    chat = uuid4()
    head = None
    for index, value in enumerate((root, "45 minuti", "la seconda", "la prima")):
        cmd = ChatSend(id=chat, request=uuid4(), parent=head, head=head, question=value)
        async with home.factory.begin() as db:
            result, job = await service.admit(
                db, home.ctx.principal, cmd, IDLE, identity=home.ctx, watch_cadence=15
            )
            assert not job
            row = await db.get(Turn, result.turn)
            assert row
            assert row.availability_receipt
            detail = reads.Historical.load(row.availability_receipt)
            if index < 3:
                assert not detail.offer
            if index < 2:
                assert isinstance(detail.reading, LimitPart)
            else:
                assert isinstance(detail.reading, ReadPart)
                assert detail.reading.result == "NO_WINDOW"
                assert detail.conditional
                assert detail.conditional.admission == "UNRESOLVED"
            if index == 3:
                assert detail.offer
                assert detail.offer.span.start.astimezone(UTC) == transition + 90 * MIN
                assert detail.offer.deadline.astimezone(UTC) == transition + 15 * MIN
        head = result.turn
        home.at += MIN
    assert await counts(home) == (0, 0, 0)


@pytest.mark.parametrize("language", ["it", "en"])
async def test_clock_reply_requires_a_matching_adopted_masked_receipt(
    home: Scenario, language: str
) -> None:
    """Synthetic interpreter, real local validation, receipt and Temporal read."""
    import json

    from dante.modules.chat import availability as reads
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.intelligence.application.turn_graph import prepare

    transition = datetime(2027, 10, 31, tzinfo=UTC)
    home.at = transition - 240 * MIN
    actor = home.ctx.principal.account_ref
    original = prepare(
        "Domani 02:15-04:00 mi trovi 30 minuti liberi?"
        if language == "it"
        else "Tomorrow find 30 free minutes from 02:15 to 04:00.",
        owner=actor,
        branch=home.chat,
        request=uuid7(),
        revision=1,
        locale=language,
        zone=home.ctx.effective_zone_id,
        accepted=home.at,
    )
    projection = build(original)
    assert projection
    payload = json.loads(projection.payload("simulated"))
    expected = (
        "day window_start window_end ask duration continuous"
        if language == "it"
        else "day ask duration continuous window_start window_end"
    ).split()
    parts = [
        {"segment": s["segment"], "quote": s["text"], "role": role, "applies_to": "query"}
        for s, role in zip(payload["segments"], expected, strict=True)
    ]
    proof = projection.verify(
        uuid7(), "simulated", json.dumps({"profile": projection.profile, "parts": parts}), 10
    )
    intent = proof.for_owner(original.bind_new_turn(original.branch, 2))
    async with home.factory.begin() as db:
        _, previous = await reads.answer(db, home.ctx, IDLE, uuid7(), intent, cadence=15)
        assert isinstance(previous.reading, LimitPart)
        # Detached fixture for the provider's completed turn. The receipt is
        # generated by the same domain owner, never parsed from answer text.
        row = Turn(
            chat_ref=original.branch,
            request_ref=original.request,
            created_at=home.at,
            question=original.text,
            request_language=language,
            read_zone=original.zone,
            model="simulated",
            status="completed",
            availability_receipt=previous.model_dump_json(),
        )
        home.at += MIN
        reply = prepare(
            "la seconda" if language == "it" else "the second",
            owner=actor,
            branch=original.branch,
            request=uuid7(),
            revision=3,
            locale=language,
            zone=original.zone,
            accepted=home.at,
        )
        source = await reads.pending_input(db, row, reply, 2, 15)
        assert source
        _, completed = await reads.answer(
            db, home.ctx, IDLE, uuid7(), reply, cadence=15, previous=source
        )
        assert isinstance(completed.reading, ReadPart)
        assert completed.reading.window
        assert completed.reading.window.start.astimezone(UTC) == transition + 75 * MIN
        row.request_ref = uuid7()
        assert not await reads.pending_input(db, row, reply, 2, 15)
        row.request_ref = original.request
        row.status = "deleted"
        assert not await reads.pending_input(db, row, reply, 2, 15)


@pytest.mark.parametrize("change_kind", ["retired", "generation", "history", "legacy"])
async def test_panel_never_reissues_an_old_offer_in_another_epoch(
    home: Scenario, change_kind: str
) -> None:
    s = home
    await prepare(s)
    panel = Access(s).panel
    q, clause = await offer(s)
    assert (await panel.offers())[0][0].clause == clause
    if change_kind == "retired":
        accepted = await panel.confirm(q, clause)
        assert (await panel.control(uuid4(), Control(accepted.watch, 1))).current == "STOPPED"
        assert (await panel.confirm(q, clause)).current == "STOPPED"
        retire_stopped_watch(s, accepted.watch)
        s.fence = replace(s.fence, epoch=2, generation=2)
    else:
        with s.admin() as conn:
            if change_kind == "history":
                s.fence = replace(s.fence, history=uuid7())
                conn.execute("UPDATE dante.watch_epoch SET history_ref=%s", (s.fence.history,))
            elif change_kind == "generation":
                s.fence = replace(s.fence, generation=2)
                conn.execute("UPDATE dante.watch_epoch SET generation=2")
            else:
                conn.execute(
                    """UPDATE dante.chat_turn SET availability_receipt=
                       (availability_receipt::jsonb - 'ingress')::text WHERE request_ref=%s""",
                    (q.request,),
                )
    with pytest.raises(WorkError, match="unavailable"):
        await panel.confirm(q, clause)
    assert await panel.offers() == ([], None)
    assert await counts(s) == (0, 0, 0)
    async with s.factory.begin() as db:
        history = await outcome(db, s.ctx.principal.account_ref, q)
        assert isinstance(history.parts[0], ReadPart)
        assert history.parts[0].result == "NO_WINDOW"
    newer = await offer(s)
    assert newer != (q, clause)
    first, replay = await asyncio.gather(panel.confirm(*newer), panel.confirm(*newer))
    assert first == replay
    assert await counts(s) == (1, 0, 0)
    with pytest.raises(WorkError, match="unavailable"):
        await panel.confirm(q, clause)
    assert await counts(s) == (1, 0, 0)


@pytest.mark.parametrize("accepted", [False, True])
async def test_swapped_offer_cannot_change_the_turn_or_authorize_a_watch(
    home: Scenario, accepted: bool
) -> None:
    s = home
    await prepare(s)
    panel = Access(s).panel
    q, first = await offer(s)
    other, second = await offer(s)
    assert first != second
    if accepted:
        await panel.confirm(q, first)
    with s.admin() as conn:
        conn.execute(
            """UPDATE dante.chat_turn SET availability_receipt=(
            SELECT availability_receipt FROM dante.chat_turn WHERE request_ref=%s)
            WHERE request_ref=%s""",
            (other.request, q.request),
        )
    with pytest.raises(WorkError):
        await panel.confirm(q, second)
    assert await counts(s) == (int(accepted), 0, 0)
    assert [item.id for item in (await panel.offers())[0]] == [other.id]
    async with s.factory.begin() as db:
        with pytest.raises(ProblemError):
            await outcome(db, s.ctx.principal.account_ref, q, authority=Access(s))


@pytest.mark.parametrize("stage", ["create", "revise", "stop"])
async def test_panel_rejects_crossed_return_after_native_write(
    home: Scenario, monkeypatch: pytest.MonkeyPatch, stage: str
) -> None:
    from dante.modules.watches import panel as surface
    from dante.modules.watches.commands import Receipt
    from dante.modules.watches.commands import apply as original

    s = home
    await prepare(s)
    panel = Access(s).panel
    q, clause = await offer(s)
    created = await panel.confirm(q, clause) if stage != "create" else None
    request = uuid7()

    async def swapped(*args: Any, **kw: Any) -> Receipt:
        result = await original(*args, **kw)
        if stage == "revise":
            return replace(result, revision=1)
        if stage == "stop":
            return replace(result, current="ACTIVE")
        return replace(result, watch=uuid7())

    monkeypatch.setattr(surface, "apply", swapped)
    if created:
        with pytest.raises(WorkError):
            await panel.control(
                request,
                Control(created.watch, 1, SPEC.deadline - MIN if stage == "revise" else None),
            )
    else:
        with pytest.raises(WorkError):
            await panel.confirm(q, clause)
    assert await counts(s) == (int(created is not None), 0, 0)
    monkeypatch.setattr(surface, "apply", original)
    admission = await panel.confirm(q, clause)
    assert admission.current == "ACTIVE"
    assert admission.revision == 1
    if created:
        assert admission == created
        action = Control(created.watch, 1, SPEC.deadline - MIN if stage == "revise" else None)
        committed = await panel.control(request, action)
        assert committed.revision == 2
        assert await panel.control(request, action) == committed
        assert (await panel.confirm(q, clause)).current == committed.current
        async with s.factory.begin() as db:
            summary = await outcome(db, s.ctx.principal.account_ref, q, authority=Access(s))
            read, watch = summary.parts
            assert isinstance(read, ReadPart)
            assert read.result == "NO_WINDOW"
            assert isinstance(watch, WatchPart)
            assert watch.current
            assert watch.clause == clause
            assert watch.current.ref == admission.watch
            assert watch.current.revision == 2
            assert watch.current.state == committed.current
            assert watch.current.deadline == (action.deadline or SPEC.deadline)
        if stage == "stop":
            assert (
                await panel.control(uuid7(), Control(created.watch, 2))
            ).original == "ALREADY_TERMINAL"
    assert await counts(s) == (1, 0, 0)


@pytest.mark.parametrize("stage", ["confirmation", "refresh", "observation", "publication"])
async def test_another_calendar_question_never_supports_a_watch(
    home: Scenario, monkeypatch: pytest.MonkeyPatch, stage: str
) -> None:
    s = home
    middle = await prepare(s)
    access = Access(s)
    panel = access.panel
    q, clause = await offer(s)
    read = availability._assess

    async def crossed(*args: Any, **kwargs: Any) -> availability.AvailabilityEvidence:
        evidence = await read(*args, **kwargs)
        basis = evidence.basis
        assert basis
        return replace(evidence, basis=replace(basis, request=replace(basis.request, minutes=44)))

    if stage == "confirmation":
        monkeypatch.setattr(availability, "_assess", crossed)
        with pytest.raises(WorkError, match="condition_unverified"):
            await panel.confirm(q, clause)
        assert await counts(s) == (0, 0, 0)
        return
    receipt = await panel.confirm(q, clause)
    await open_slot(s, middle)
    s.at += 15 * MIN
    if stage == "refresh":
        monkeypatch.setattr(availability, "_assess", crossed)
        current = await panel.refresh(receipt.watch)
        assert current.status == "UNKNOWN"
        assert not current.first
    else:
        claim = await s.acquire()
        assert claim
        sample = await access.calendar.observe(claim)
        assert sample.state == "WINDOW"
        monkeypatch.setattr(availability, "_assess", crossed)
        if stage == "observation":
            assert (await access.calendar.observe(claim)).state == "UNKNOWN"
        assert await finish(s.factory, access, claim, sample, access.calendar) == "ACTIVE"
        assert (await panel.read(receipt.watch)).unknown == 1
    assert await counts(s) == (1, 0, 0)


def monitor_client(s: Scenario) -> httpx2.AsyncClient:
    from types import SimpleNamespace

    from fastapi import FastAPI

    from dante.context.dependencies import require_mutating_dante_context
    from dante.modules.chat import api as chat
    from dante.modules.watches import api as notifications
    from dante.platform.config.settings import Environment
    from dante.platform.http.problem import install_problem_handlers

    app = FastAPI()
    install_problem_handlers(app)
    app.include_router(chat.router)
    app.include_router(notifications.router)
    app.state.settings = SimpleNamespace(env=Environment.UAT)
    app.state.database_runtime = SimpleNamespace(session_factory=s.factory)
    app.state.auth_runtime = SimpleNamespace(service=SimpleNamespace(session_idle_seconds=IDLE))
    app.state.watch_authority = Access(s)
    app.dependency_overrides[require_mutating_dante_context] = lambda: s.ctx
    return httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=app), base_url="https://dante.test/api/v1/"
    )


async def test_watch_outlives_http_and_follows_its_owner_across_conversations(
    home: Scenario,
) -> None:
    s = home
    middle = await prepare(s)

    query = {"id": str(uuid4()), "request": str(uuid4())}
    async with monitor_client(s) as first:
        turn = await first.post("chat/send", json=dict(query, question=ASK))
        assert turn.status_code == 200
        assert turn.json()["state"] == "completed"
        status = await first.post("chat/outcome", json=query)
        watch = status.json()["parts"][1]
        assert watch["admission"] == "UNRESOLVED"
        assert watch["current"] is None
        assert await counts(s) == (0, 0, 0)
        consent = dict(query, clause=watch["clause"])
        confirmed = await first.post("notifications/confirm", json=consent)
        assert confirmed.status_code == 200
        receipt = confirmed.json()
        ref = receipt["watch"]
        assert receipt["original"] == "ACCEPTED"
        assert receipt["current"] == "ACTIVE"

    # No HTTP request or application instance survives. The independent job does.
    assert await counts(s) == (1, 0, 0)
    async with monitor_client(s) as second:
        other = {"id": str(s.chat)}
        window = await second.post("chat/window", json=other)
        assert window.status_code == 200
        assert ref not in window.text
        mixed = await second.post("notifications/confirm", json={**consent, **other})
        assert mixed.status_code == 404
        assert ref not in mixed.text
        assert (await second.post("notifications/confirm", json=consent)).json() == receipt
        page = await second.post("notifications/list", json={"section": "monitoring"})
        (item,) = page.json()["items"]
        assert item["ref"] == ref
        assert item["state"] == "ACTIVE"
        assert not page.json()["offers"]

    await open_slot(s, middle)
    s.at += 15 * MIN
    claim = await s.acquire()
    assert claim
    access = Access(s)
    sample = await access.calendar.observe(claim)
    assert sample.state == "WINDOW"
    assert await finish(s.factory, access, claim, sample, access.calendar) == "PUBLISHED"
    assert not await s.acquire()

    async with monitor_client(s) as third:
        assert (await third.post("chat/window", json=other)).status_code == 200
        page = await third.post("notifications/list", json={"section": "notifications"})
        (item,) = page.json()["items"]
        assert item["ref"] == ref
        assert item["state"] == "PUBLISHED"
        card = item["card"]
        assert card["opened"] is None
        replay = await third.post("notifications/confirm", json=consent)
        assert replay.json() == dict(receipt, current="PUBLISHED")
        recovered = await third.post("chat/outcome", json=query)
        view = recovered.json()["parts"][1]["current"]
        assert view["state"] == "PUBLISHED"
        assert view["ref"] == ref
        assert view["card_ref"] == card["ref"]
        assert (await third.post("notifications/badge")).json() == {"unread": 1}
        opened = await third.post("notifications/open", json={"ref": ref, "card": card["ref"]})
        assert opened.json() == {"unread": 0}
    assert await counts(s) == (1, 1, 1)


@pytest.mark.parametrize("requested", [False, True])
@pytest.mark.parametrize("approved", [False, True])
async def test_consumed_alert_cannot_grant_a_later_move_or_its_receipt(
    home: Scenario, requested: bool, approved: bool
) -> None:
    from tests.integration.database.watch_support import materialize_routine

    s = home
    access = Access(s)
    middle = await prepare(s)
    q, clause = await offer(s)
    watch = await access.panel.confirm(q, clause)
    await open_slot(s, middle)
    s.at += 15 * MIN
    claim = await s.acquire()
    assert claim
    sample = await access.calendar.observe(claim)
    assert sample.state == "WINDOW"
    assert await finish(s.factory, access, claim, sample, access.calendar) == "PUBLISHED"
    original = await access.panel.read(watch.watch)
    assert original.card
    day = max(datetime.now(UTC).date(), s.at.date()) + timedelta(days=2)
    await materialize_routine(s, day, "Restauro", SPEC.zone)
    async with s.factory.begin() as db:
        next_day = day + timedelta(days=1)
        other = await availability.personal_day(db, s.ctx, next_day)
        assert other
        assert other.occupied

    async with monitor_client(s) as client:
        msg = f"Sposta solo Restauro del {day} alle 11:30"
        if requested:
            msg += ", mandami una notifica"
        body = {"id": str(uuid7()), "request": str(uuid7()), "question": msg}
        preview = await client.post("chat/send", json=body)
        assert preview.status_code == 200
        assert not preview.json()["timeline_changed"]
        head = preview.json()["turn"]
        section = {"section": "notifications"}
        start = await client.post("notifications/list", json=section)
        assert not start.json()["moves"]
        assert (await client.post("notifications/badge")).json() == {"unread": 1}
        decision = dict(
            body,
            head=head,
            parent=head,
            request=str(uuid7()),
            question="Confermo" if approved else "No",
        )
        result = await client.post("chat/send", json=decision)
        assert result.status_code == 200
        assert result.json()["timeline_changed"] is approved
        assert (await client.post("chat/send", json=decision)).json() == result.json()
        moves = (await client.post("notifications/list", json=section)).json()["moves"]
        assert len(moves) == int(requested and approved)
        wrong = await client.post("notifications/open-move", json={"ref": str(original.card.ref)})
        assert wrong.status_code == 404
        assert (await client.post("notifications/badge")).json() == {"unread": 1 + len(moves)}
        if moves:
            assert moves[0]["ref"] != str(original.card.ref)
            opened = await client.post("notifications/open-move", json={"ref": moves[0]["ref"]})
            assert opened.json() == {"unread": 1}
        assert await access.panel.read(watch.watch) == original
        replay = await access.panel.confirm(q, clause)
        assert replay.watch == watch.watch
        assert replay.current == "PUBLISHED"
    assert await counts(s) == (1, 1, 1)
    async with s.factory.begin() as db:
        current = await availability.personal_day(db, s.ctx, next_day)
        assert current
        assert current.occupied == other.occupied
    with s.admin() as conn:
        # Opening the monitored slot already revised a different schedule.
        assert conn.execute(
            "SELECT count(*) FILTER (WHERE schedule_ref = %s), count(*) "
            "FROM dante.schedule_revision_operation",
            (middle.schedule.schedule_ref,),
        ).fetchone() == (1, 1 + int(approved))


@pytest.mark.parametrize("first_wants_notice", [True, False])
async def test_move_receipt_stays_bound_to_the_deciding_conversation(
    home: Scenario, first_wants_notice: bool
) -> None:
    from tests.integration.database.watch_support import materialize_routine

    s = home
    day = max(datetime.now(UTC).date(), s.at.date()) + timedelta(days=2)
    await materialize_routine(s, day, "Quartetto", SPEC.zone)
    message = f"Sposta solo Quartetto del {day} alle 11:30"
    # Deliberately reuse client keys across two conversation namespaces.
    preview_key, confirmation_key = str(uuid7()), str(uuid7())
    commands = []
    for notify in (first_wants_notice, not first_wants_notice):
        query = {
            "id": str(uuid7()),
            "request": preview_key,
            "question": message + (", mandami una notifica" if notify else ""),
        }
        async with monitor_client(s) as client:
            response = await client.post("chat/send", json=query)
            assert response.status_code == 200
            assert not response.json()["timeline_changed"]
            head = response.json()["turn"]
            commands.append(
                dict(query, parent=head, head=head, question="Confermo", request=confirmation_key)
            )

    first, second = commands
    assert first["parent"] != second["parent"]
    async with monitor_client(s) as client:
        swapped = dict(first, id=second["id"])
        assert (await client.post("chat/send", json=swapped)).status_code == 409
        winner = await client.post("chat/send", json=first)
        assert winner.status_code == 200
        assert winner.json()["timeline_changed"]
    async with monitor_client(s) as restarted:
        stale = await restarted.post("chat/send", json=second)
        assert stale.status_code == 200
        assert not stale.json()["timeline_changed"]
        assert stale.json()["turn"] != winner.json()["turn"]
        for command, expected in ((second, stale), (first, winner)):
            replay = await restarted.post("chat/send", json=command)
            assert replay.json() == expected.json()
        assert (await restarted.post("notifications/badge")).json() == {
            "unread": int(first_wants_notice)
        }
    with s.admin() as conn:
        assert conn.execute(
            "SELECT count(*) FROM dante.schedule_revision_operation"
        ).fetchone() == (1,)
        assert conn.execute(
            "SELECT operation_id,notice_state FROM dante.plan_move_receipt"
        ).fetchall() == [
            ("chat:" + winner.json()["turn"], "PUBLISHED" if first_wants_notice else "NONE")
        ]


@pytest.mark.parametrize("delivery", ["queue", "ui", "race"])
async def test_same_acceptance_from_chat_and_pending_queue(home: Scenario, delivery: str) -> None:
    from sqlalchemy import event
    from tests.integration.commit_support import lost_commit
    from tests.integration.database.watch_support import materialize_routine

    from dante.modules.chat import move_receipt
    from dante.platform.database.mappings.plan_move import PlanMoveReceiptRow as Receipt

    s = home
    day = max(datetime.now(UTC).date(), s.at.date()) + timedelta(days=2)
    await materialize_routine(s, day, "Quartetto", SPEC.zone)

    async def preview(time: str, *, notify: bool = False) -> dict[str, str]:
        message = f"Sposta solo Quartetto del {day} alle {time}"
        query = {
            "id": str(uuid7()),
            "request": str(uuid7()),
            "question": message + (", mandami una notifica" if notify else ""),
        }
        async with monitor_client(s) as client:
            response = await client.post("chat/send", json=query)
            assert response.status_code == 200
            assert not response.json()["timeline_changed"]
            head = response.json()["turn"]
            return dict(query, parent=head, head=head, question="Confermo", request=str(uuid7()))

    first = await preview("11:30", notify=True)
    stale = await preview("14:25")
    engine = s.factory.kw["bind"]
    async with monitor_client(s) as client:
        with lost_commit(engine, "UPDATE dante.plan_move_receipt", committed=False):
            winner = await client.post("chat/send", json=first)
        assert winner.status_code == 200
        assert winner.json()["timeline_changed"]

    async def again() -> None:
        async with monitor_client(s) as client:
            assert (await client.post("chat/send", json=first)).json() == winner.json()

    async def recover() -> int:
        return len(await move_receipt.recover(s.factory, s.ctx, IDLE))

    reads: list[str] = []

    def observe(_conn: Any, _cursor: Any, statement: str, *args: Any) -> None:
        if "FROM dante.plan_move_receipt" in statement:
            reads.append(statement)

    async with s.factory.begin() as writer:
        held = (await writer.scalars(select(Receipt).with_for_update())).one()
        assert held.notice_state == "PENDING"
        assert held.operation_id == "chat:" + winner.json()["turn"]
        basis = (held.proposal_ref, held.intent_fingerprint, held.due_before, held.result_state)
        event.listen(engine.sync_engine, "before_cursor_execute", observe)
        try:
            await again()
            assert await recover() == 0
        finally:
            event.remove(engine.sync_engine, "before_cursor_execute", observe)
        assert len(reads) == 2
        assert all("FOR UPDATE SKIP LOCKED" in sql for sql in reads)

    if delivery == "queue":
        assert await recover() == 1
        await again()
    elif delivery == "ui":
        await again()
    else:
        await asyncio.gather(again(), recover())
    assert await recover() == 0
    async with monitor_client(s) as client:
        assert (await client.post("notifications/badge")).json() == {"unread": 1}
        rejected = await client.post("chat/send", json=stale)
        assert rejected.status_code == 200
        assert not rejected.json()["timeline_changed"]
        next_move = await client.post("chat/send", json=await preview("15:10"))
        assert next_move.status_code == 200
        assert next_move.json()["timeline_changed"]
    await again()
    assert await recover() == 0
    async with s.factory.begin() as db:
        original, latest = (await db.scalars(select(Receipt).order_by(Receipt.starts_at))).all()
        assert (
            original.proposal_ref,
            original.intent_fingerprint,
            original.due_before,
            original.result_state,
        ) == basis
        assert original.notice_state == "PUBLISHED"
        assert original.published_at is not None
        assert original.due_before is not None
        assert original.published_at < original.due_before
        assert latest.operation_id == "chat:" + next_move.json()["turn"]
        assert latest.proposal_ref != original.proposal_ref
        assert latest.occurrence_ref == original.occurrence_ref
        assert latest.schedule_ref == original.schedule_ref
        assert latest.prior_state == original.result_state
        assert latest.notice_state == "NONE"
        (card,) = await move_receipt.cards(db, s.ctx, IDLE)
        assert card.ref == original.card_ref
    with s.admin() as conn:
        assert conn.execute(
            "SELECT count(*) FROM dante.schedule_revision_operation"
        ).fetchone() == (2,)


@pytest.mark.parametrize(
    "loss",
    [
        "deadline",
        "check",
        "controls",
        "expose",
        "publish",
        "revoked",
        "source",
        "capacity",
        "cadence",
    ],
)
async def test_publication_rechecks_authority_after_last_sql_wait(
    home: Scenario, monkeypatch: pytest.MonkeyPatch, loss: str
) -> None:
    from dante.modules.watches import worker

    middle = await prepare(home)
    access = Access(home)
    await access.panel.confirm(*await offer(home))
    await open_slot(home, middle)
    home.at = BASE + 15 * MIN
    claim = await home.acquire()
    assert claim
    sample = await access.calendar.observe(claim)
    assert sample.state == "WINDOW"
    cancel = worker.cancel_pending

    async def lose_authority(db: AsyncSession, watch: Watch) -> None:
        await cancel(db, watch)
        assert watch.state == "PUBLISHED"
        if loss == "deadline":
            home.at = claim.until
        elif loss == "revoked":
            access.settings = replace(ENABLED, revoked=True)
        elif loss == "source":
            access.settings = replace(ENABLED, source="UNKNOWN")
        else:
            access.settings = replace(
                ENABLED,
                capacity=6 if loss == "capacity" else ENABLED.capacity,
                cadence_minutes=30 if loss == "cadence" else ENABLED.cadence_minutes,
                check=loss != "check",
                controls=loss != "controls",
                expose=loss != "expose",
                publish=loss != "publish",
            )

    with monkeypatch.context() as patch:
        patch.setattr(worker, "cancel_pending", lose_authority)
        with pytest.raises(WorkError, match="stale_publication"):
            await finish(home.factory, access, claim, sample, access.calendar)
    assert await counts(home) == (1, 0, 0)
    if loss != "deadline":
        access.settings = ENABLED
        assert await finish(home.factory, access, claim, sample, access.calendar) == "PUBLISHED"
        assert await counts(home) == (1, 1, 1)


async def test_runtime_publication_event_rejects_reentry_after_commit_and_on_redelivery(
    home: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dante.modules.watches.queue import PublicationBus, Published

    s = home
    middle = await prepare(s)
    access = Access(s)
    receipt = await access.panel.confirm(*await offer(s))
    await open_slot(s, middle)
    s.at = BASE + 15 * MIN
    bus = PublicationBus(frozenset({"watch", "unregistered"}))
    runtime = WatchRuntime(access, (s.fence,), publications=bus)

    def counters() -> tuple[int, ...]:
        with s.admin() as conn:
            row = conn.execute("""SELECT (SELECT count(*) FROM dante.chat_attempt),
                (SELECT count(*) FROM dante.private_watch),(SELECT count(*) FROM dante.watch_check),
                (SELECT count(*) FROM dante.watch_consumption),(SELECT count(*) FROM dante.watch_publication)""").fetchone()
            assert row
            return tuple(row)

    assert counters() == (0, 1, 1, 1, 0)
    delivered = asyncio.Event()
    real_emit = PublicationBus.emit

    async def observe(*args: Any, **kwargs: Any) -> Any:
        result = await real_emit(*args, **kwargs)
        delivered.set()
        return result

    monkeypatch.setattr(PublicationBus, "emit", observe)
    async with runtime.running(s.factory):
        async with asyncio.timeout(12):
            await delivered.wait()
        assert bus.decisions == {"RULE_REENTRY": 1, "EDGE_DENIED": 1}
    card = (await access.panel.read(receipt.watch)).card
    assert card
    event = Published(receipt.watch, card.ref)
    await s.factory.kw["bind"].dispose()
    results = await asyncio.gather(*(bus.emit(s.factory, access, s.fence, event) for _ in range(3)))
    assert all(r.recipient is None for group in results for r in group)
    assert bus.decisions == {"RULE_REENTRY": 4, "EDGE_DENIED": 4}
    access.settings = replace(ENABLED, expose=False)
    with pytest.raises(WorkError, match="unproven_publication"):
        await bus.emit(s.factory, access, s.fence, event)
    assert counters() == (0, 1, 1, 1, 1)
    assert await counts(s) == (1, 1, 1)


async def test_withheld_post_commit_event_never_reopens_a_finished_check(
    home: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dante.modules.watches.queue import PublicationBus

    middle = await prepare(home)
    access = Access(home)
    await access.panel.confirm(*await offer(home))
    await open_slot(home, middle)
    home.at = BASE + 15 * MIN
    bus = PublicationBus(frozenset({"watch"}))
    runner = await Worker.start(home.factory, access, home.fence)
    original = PublicationBus.emit

    async def revoke(*args: Any, **kwargs: Any) -> Any:
        assert await counts(home) == (1, 1, 1)
        access.settings = replace(ENABLED, expose=False)
        return await original(*args, **kwargs)

    monkeypatch.setattr(PublicationBus, "emit", revoke)
    assert await runner.run_once(MIN, access.calendar, bus=bus) == "PUBLISHED"
    assert bus.decisions == {"WITHHELD": 1}
    assert await runner.run_once(MIN, access.calendar, bus=bus) is None
    assert await counts(home) == (1, 1, 1)


@pytest.mark.parametrize("reoccupied", [False, True])
async def test_sampling_reports_only_the_current_window_after_a_transient_gap(
    home: Scenario, reoccupied: bool
) -> None:
    access = Access(home)
    middle = await prepare(home)
    receipt = await access.panel.confirm(*await offer(home))
    worker = await Worker.start(home.factory, access, home.fence)
    home.at = BASE + 15 * MIN
    assert await worker.run_once(MIN, access.calendar) == "ACTIVE"
    home.at += MIN
    await open_slot(home, middle)
    assert await worker.run_once(MIN, access.calendar) is None
    home.at += MIN
    if reoccupied:
        await block(home, 60, 75)
    home.at = BASE + 30 * MIN
    assert await worker.run_once(MIN, access.calendar) == ("ACTIVE" if reoccupied else "PUBLISHED")
    result = await access.panel.read(receipt.watch)
    assert (result.card is None) == reoccupied
    assert result.sampling is (Sampling.UNRESOLVED if reoccupied else Sampling.PUBLISHED)
    assert await counts(home) == (1, int(not reoccupied), int(not reoccupied))
    assert await access.panel.unread() == int(not reoccupied)


@pytest.mark.parametrize("opened", [False, True])
async def test_hidden_card_never_rearms_a_watch_after_a_deadline_change(
    home: Scenario, opened: bool
) -> None:
    access = Access(home)
    middle = await prepare(home)
    query, clause = await offer(home)
    receipt = await access.panel.confirm(query, clause)
    await open_slot(home, middle)
    home.at += 15 * MIN
    claim = await home.acquire()
    assert claim
    sample = await access.calendar.observe(claim)
    assert await finish(home.factory, access, claim, sample, access.calendar) == "PUBLISHED"
    initial = await access.panel.read(receipt.watch)
    assert initial.card
    if opened:
        await access.panel.opened(receipt.watch, initial.card.ref)
    access.settings = replace(ENABLED, expose=False)
    (hidden,) = await access.panel.inventory(section="notifications")
    assert hidden.card is None
    assert hidden.state == "PUBLISHED"
    assert await access.panel.explain(receipt.watch) is None
    assert await access.panel.unread() == 0
    key = uuid7()
    action = Control(receipt.watch, receipt.revision, BASE + 90 * MIN)
    with pytest.raises(WorkError, match="unavailable"):
        await access.panel.control(key, action)
    access.settings = ENABLED
    with pytest.raises(WorkError, match="terminal"):
        await access.panel.control(key, action)
    home.at += 15 * MIN
    assert not await home.acquire()
    assert not await access.panel.inventory(active=True)
    visible = await access.panel.read(receipt.watch)
    assert visible.card
    assert visible.card.ref == initial.card.ref
    assert visible.revision == initial.revision
    assert visible.deadline == initial.deadline
    assert (visible.card.opened is not None) == opened
    reason = await access.panel.explain(receipt.watch)
    assert reason is not None
    assert reason.contact is (ContactFact.OPENING_RECORDED if opened else ContactFact.PUBLISHED)
    assert reason.sampling is Sampling.PUBLISHED
    assert await access.panel.unread() == int(not opened)
    assert await counts(home) == (1, 1, 1)


@pytest.mark.parametrize("after", ["covered", "stop", "unavailable"])
async def test_credit_loss_after_confirmation_preserves_only_the_covered_work(
    home: Scenario, monkeypatch: pytest.MonkeyPatch, after: str
) -> None:
    from dante.modules.intelligence import home_gateway
    from dante.modules.intelligence.adapters.outbound.model import home as model
    from dante.platform.database.mappings.chat import ChatAttemptRow

    s = home
    access = Access(s)
    panel = access.panel
    middle = await prepare(s)
    monkeypatch.setattr(model, "LIMIT", 10**12)
    async with s.factory.begin() as db:
        initial = await lock_roots(db, s.ctx.self_person_ref)
    q, clause = await offer(s)
    assert await counts(s) == (0, 0, 0)
    accepted = await panel.confirm(q, clause)
    assert accepted.original == "ACCEPTED"

    def offline() -> str:
        raise OSError("optional provider unavailable")

    monkeypatch.setattr(model, "LIMIT", 0)
    monkeypatch.setattr(model, "credential", offline)
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    assert not home_gateway.available()
    access.settings = replace(ENABLED, admit=False, check=after != "unavailable")
    async with s.factory.begin() as db:
        history = await outcome(db, s.ctx.principal.account_ref, q, authority=access)
        part = history.parts[1]
        assert isinstance(part, WatchPart)
        assert part.admission == "ACCEPTED"
        assert await lock_roots(db, s.ctx.self_person_ref) == initial
        assert await db.scalar(select(func.count()).select_from(ChatAttemptRow)) == 0
    existing = await panel.read(accepted.watch)
    assert existing.impaired == (after == "unavailable")
    if after == "covered":
        await open_slot(s, middle)
        s.at += 15 * MIN
        worker = await Worker.start(s.factory, access, s.fence)
        assert await worker.run_once(MIN, access.calendar) == "PUBLISHED"
        assert await worker.run_once(MIN, access.calendar) is None
        assert (await panel.read(accepted.watch)).state == "PUBLISHED"
        assert await counts(s) == (1, 1, 1)
    else:
        stopped = await panel.control(uuid7(), Control(accepted.watch, accepted.revision))
        assert stopped.current == "STOPPED"
        assert await counts(s) == (1, 0, 0)
    async with s.factory.begin() as db:
        assert await db.scalar(select(func.count()).select_from(ChatAttemptRow)) == 0


@pytest.mark.parametrize("workers", [2, 3])
async def test_distinct_trace_roots_do_not_multiply_a_reclaimed_check(
    home: Scenario,
    workers: int,
) -> None:
    from opentelemetry.context import Context
    from opentelemetry.sdk.trace import TracerProvider

    from dante.modules.watches.worker import Claim, Observation

    s = home
    access = Access(s)
    middle = await prepare(s)
    receipt = await access.panel.confirm(*await offer(s))
    await open_slot(s, middle)
    s.at += 15 * MIN
    provider = TracerProvider(shutdown_on_exit=False)
    tracer = provider.get_tracer("test.private.check")
    traces = set()
    leases: list[tuple[Claim, Observation]] = []
    try:
        for index in range(workers):
            with tracer.start_as_current_span("check", context=Context()) as span:
                traces.add(span.get_span_context().trace_id)
                claim = await s.acquire()
                assert claim
                assert claim.watch == receipt.watch
                sample = await access.calendar.observe(claim)
                assert sample.state == "WINDOW"
                async with s.factory.begin() as db:
                    held = await db.get(Check, (*s.fence.owner.key, claim.watch, claim.check))
                    assert held
                    assert (held.generation, held.worker_ref) == (claim.generation, claim.worker)
                if leases:
                    prior, _ = leases[-1]
                    assert claim.check == prior.check
                    assert claim.generation == prior.generation + 1
                leases.append((claim, sample))
                if index + 1 < workers:
                    s.at = claim.until
                else:
                    assert (
                        await finish(s.factory, access, claim, sample, access.calendar)
                        == "PUBLISHED"
                    )
        assert len(traces) == workers
        assert len({lease.worker for lease, _ in leases}) == workers
        explanation = await access.panel.explain(receipt.watch)
        assert explanation is not None
        assert explanation.contact is ContactFact.PUBLISHED
        for stale, observation in leases[:-1]:
            with pytest.raises(WorkError, match="lost_claim"):
                await finish(s.factory, access, stale, observation, access.calendar)
    finally:
        provider.shutdown()
    first = await access.panel.read(receipt.watch)
    second = await access.panel.read(receipt.watch)
    assert first.card
    assert second.card == first.card
    async with s.factory.begin() as db:
        publication = (await db.scalars(select(Publication))).one()
        last, _ = leases[-1]
        assert publication.card_ref == first.card.ref
        assert publication.check_ref == last.check
        recorded = await db.get(Check, (*s.fence.owner.key, receipt.watch, last.check))
        assert recorded
        assert (recorded.generation, recorded.state) == (last.generation, "WINDOW")


@pytest.mark.parametrize("change", ["capacity", "cadence", "controls", "still_covered"])
async def test_remaining_grid_governs_observation_and_recovery(
    home: Scenario, change: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    access = Access(home)
    middle = await prepare(home)
    receipt = await access.panel.confirm(*await offer(home))
    await open_slot(home, middle)
    home.at += 15 * MIN
    claim = await home.acquire()
    assert claim
    covered = change == "still_covered"
    # Seven autonomous checks before the excluded two-hour deadline.
    access.settings = replace(
        ENABLED,
        admit=False,
        capacity=6 if change == "capacity" else 7,
        cadence_minutes=30 if change == "cadence" else 15,
        controls=change != "controls",
    )
    assert (await access.panel.read(receipt.watch)).impaired is not covered
    reads = 0
    original = availability._assess

    # The protected read must not start when the live policy is insufficient.
    async def counted(*args: Any, **kwargs: Any) -> Any:
        nonlocal reads
        reads += 1
        return await original(*args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(availability, "_assess", counted)
        observation = await access.calendar.observe(claim)
        assert observation.state == ("WINDOW" if covered else "UNKNOWN")
        outcome = await finish(home.factory, access, claim, observation, access.calendar)
    if covered:
        assert reads == 2
        assert outcome == "PUBLISHED"
        assert await counts(home) == (1, 1, 1)
    else:
        assert reads == 0
        assert outcome == "ACTIVE"
        item = await access.panel.read(receipt.watch)
        assert item.unknown == 1
        assert item.following == BASE + 30 * MIN
        assert await counts(home) == (1, 0, 0)
        access.settings = replace(ENABLED, admit=False, capacity=7)
        home.at += 15 * MIN
        worker = await Worker.start(home.factory, access, home.fence)
        assert await worker.run_once(MIN, access.calendar) == "PUBLISHED"
        assert await counts(home) == (1, 1, 1)


async def test_grid_revision_respects_current_ceiling_and_preserves_stop(home: Scenario) -> None:
    access = Access(home)
    await prepare(home)
    receipt = await access.panel.confirm(*await offer(home))
    # A revision consumes a fresh reservation even at the same clock instant.
    change = Control(receipt.watch, receipt.revision, BASE + 90 * MIN)
    access.settings = replace(ENABLED, capacity=5)
    with pytest.raises(WorkError, match="capacity"):
        await access.panel.control(uuid7(), change)
    old = await access.panel.read(receipt.watch)
    assert old.revision == receipt.revision
    assert old.deadline == SPEC.deadline
    assert old.impaired
    access.settings = replace(ENABLED, capacity=6)
    revised = await access.panel.control(uuid7(), change)
    assert revised.revision == receipt.revision + 1
    assert not (await access.panel.read(receipt.watch)).impaired
    access.settings = replace(ENABLED, capacity=0, admit=False)
    stopped = await access.panel.control(uuid7(), Control(receipt.watch, revised.revision))
    assert stopped.current == "STOPPED"
    assert await counts(home) == (1, 0, 0)


async def test_last_check_needs_time_to_close_at_confirmation_and_revision(home: Scenario) -> None:
    from dante.modules.watches.capacity import Boundary, Timing

    class TimedAccess(Access):
        execution_boundary = Boundary(
            uuid7(), 1, Timing(timedelta(seconds=15), timedelta(seconds=10), timedelta(seconds=5))
        )

    s = home
    access = TimedAccess(s)
    # Timed confirmations also need the real shared pool for future checks.
    with s.admin() as conn:
        conn.execute(
            "INSERT INTO dante.execution_pool VALUES (%s,1,0,2,1,0,1,1,1,1,0)",
            (access.execution_boundary.scope,),
        )
    await prepare(s)
    s.at = BASE + 15 * MIN - timedelta(seconds=30)
    query, clause = await offer(s)
    # The last nominal check would end exactly at the exclusive deadline.
    with pytest.raises(WorkError, match="capacity"):
        await access.panel.confirm(query, clause)
    assert await counts(s) == (0, 0, 0)
    assert await access.panel.offers() == ([], None)
    s.at = BASE + 15 * MIN
    assert len((await access.panel.offers())[0]) == 1
    receipt = await access.panel.confirm(query, clause)
    with pytest.raises(WorkError, match="capacity"):
        await access.panel.control(
            uuid4(), Control(receipt.watch, 1, BASE + 90 * MIN + timedelta(seconds=30))
        )
    assert (await access.panel.read(receipt.watch)).revision == 1
    revised = await access.panel.control(
        uuid4(), Control(receipt.watch, 1, BASE + 90 * MIN + timedelta(seconds=31))
    )
    assert revised.revision == 2
    access.execution_boundary = replace(access.execution_boundary, timing=Timing(MIN))
    item = await access.panel.read(receipt.watch)
    assert item.impaired
    assert item.sampling is Sampling.INCOMPLETE
    assert (await access.panel.confirm(query, clause)).watch == receipt.watch
    assert (await access.panel.control(uuid4(), Control(receipt.watch, 2))).current == "STOPPED"


@pytest.mark.parametrize("damage", ["shift", "shift_published", "orphan", "next_position"])
async def test_restored_sample_requires_its_original_grid_position(
    home: Scenario, damage: str
) -> None:
    middle = await prepare(home)
    access = Access(home)
    receipt = await access.panel.confirm(*await offer(home))
    published = damage == "shift_published"
    if published:
        await open_slot(home, middle)
    home.at += 15 * MIN
    claim = await home.acquire()
    assert claim
    observation = await access.calendar.observe(claim)
    result = await finish(home.factory, access, claim, observation, access.calendar)
    assert result == ("PUBLISHED" if published else "ACTIVE")
    assert (await access.panel.read(receipt.watch)).last_valid == home.at
    # Inconsistent disposable restore, still satisfying the row-local time checks.
    with home.admin() as conn:
        if damage == "orphan":
            conn.execute(
                "UPDATE dante.watch_check SET state='WINDOW' WHERE watch_ref=%s AND check_ref=%s",
                (receipt.watch, claim.check),
            )
        elif damage == "next_position":
            home.at += 15 * MIN
            conn.execute(
                "UPDATE dante.watch_check SET observed_at=%s WHERE watch_ref=%s AND check_ref=%s",
                (home.at, receipt.watch, claim.check),
            )
        else:
            conn.execute(
                "UPDATE dante.watch_check SET due_at=due_at-interval '1 microsecond' WHERE watch_ref=%s AND check_ref=%s",
                (receipt.watch, claim.check),
            )
    with pytest.raises(WorkError, match="unproven"):
        await access.panel.explain(receipt.watch)
    with pytest.raises(WorkError, match="unproven"):
        await access.panel.read(receipt.watch)
    with pytest.raises(WorkError, match="unproven"):
        await access.panel.inventory()
    assert await access.panel.unread() == 0
    from dante.modules.watches.recovery import preflight, read_isolated

    with pytest.raises(WorkError, match="unproven"):
        async with home.factory.begin() as db:
            await preflight(db, home, home.fence)
    with home.admin() as conn:
        conn.execute(
            "UPDATE dante.watch_epoch SET state='ISOLATED',generation=generation+1 WHERE history_ref=%s",
            (home.fence.history,),
        )
    with pytest.raises(WorkError, match="unproven"):
        async with home.factory.begin() as db:
            await read_isolated(db, home.fence.owner, home.fence.epoch)


async def test_concurrent_issuance_preserves_original_key_and_expiry_across_epochs(
    home: Scenario,
) -> None:
    first, other = await asyncio.gather(home.envelope(), home.envelope())
    assert first == other
    prior = home.fence
    with home.admin() as db:
        db.execute(
            "UPDATE dante.watch_epoch SET state='ISOLATED' WHERE account_ref=%s AND epoch=1",
            (prior.owner.account,),
        )
        db.execute(
            """INSERT INTO dante.watch_epoch VALUES
            (%s,%s,2,%s,2,'OPEN',%s,%s,1,1)""",
            (*prior.owner.key, prior.history, BASE, BASE + 240 * MIN),
        )
    home.fence = replace(prior, epoch=2, generation=2)
    issued = home.at
    home.at += MIN
    assert await home.envelope() == first
    with pytest.raises(WorkError, match="missing"):
        await home.submit(first)
    with home.admin() as db:
        assert db.execute(
            "SELECT epoch,envelope_ref,issued_at,expires_at FROM dante.watch_command"
        ).fetchall() == [(1, first, issued, issued + 5 * MIN)]
        assert db.execute("SELECT count(*) FROM dante.private_watch").fetchone() == (0,)


async def test_confirmation_and_stop_release_waiters_without_spending_the_key(
    home: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dante.modules.watches import authority

    await prepare(home)
    q, clause = await offer(home)
    panel = Access(home).panel
    with monkeypatch.context() as patch:
        patch.setattr(authority, "COMMAND_SECONDS", 0.15)
        async with home.factory.begin() as db:
            await authority.lock_owner(db, home.fence.owner)
            with pytest.raises(WorkError, match="timeout"):
                await asyncio.wait_for(panel.confirm(q, clause), 2)
    assert not await panel.inventory(active=True)
    receipt = await panel.confirm(q, clause)
    action = Control(receipt.watch, receipt.revision)
    request_ref = uuid7()
    with monkeypatch.context() as patch:
        patch.setattr(authority, "COMMAND_SECONDS", 0.15)
        async with home.factory.begin() as db:
            await authority.lock_owner(db, home.fence.owner)
            with pytest.raises(WorkError, match="timeout"):
                await asyncio.wait_for(panel.control(request_ref, action), 2)
    assert (await panel.confirm(q, clause)).current == receipt.current
    assert (await panel.control(request_ref, action)).current == "STOPPED"
    assert (await panel.control(request_ref, action)).current == "STOPPED"
    with home.admin() as conn:
        assert conn.execute(
            "select kind,count(*) from dante.watch_command group by kind order by kind"
        ).fetchall() == [("CREATE", 1), ("STOP", 1)]


@pytest.mark.parametrize("operation", ["badge", "read", "history", "open"])
async def test_notification_rechecks_database_time_after_sql(
    home: Scenario, operation: str
) -> None:
    access = Access(home)
    receipt = await home.submit(await home.envelope())
    home.at += 15 * MIN
    claim = await home.acquire()
    assert claim
    assert await finish(home.factory, access, claim, home.window(), home) == "PUBLISHED"
    card = (await access.panel.read(receipt.watch)).card
    assert card
    statement = {
        "open": "UPDATE dante.private_watch SET opened_at",
        "badge": "JOIN dante.watch_publication",
    }.get(operation, "FROM dante.watch_publication")
    with expire_after_sql(home, access.panel, statement) as panel:
        if operation == "badge":
            pending: Awaitable[object] = panel.unread()
        elif operation == "read":
            pending = panel.read(receipt.watch)
        elif operation == "history":
            pending = panel.inventory(section="history")
        else:
            pending = panel.opened(receipt.watch, card.ref)
        with pytest.raises(WorkError, match="unproven_history"):
            await pending
    assert await access.panel.unread() == 1
    assert (await access.panel.read(receipt.watch)).card == card
    opened = await access.panel.opened(receipt.watch, card.ref)
    assert await access.panel.opened(receipt.watch, card.ref) == opened
    assert await access.panel.unread() == 0


async def test_cadence_rechecks_database_time_after_epoch_read(home: Scenario) -> None:
    access = Access(home)
    assert await access.panel.cadence() == 15
    with expire_after_sql(home, access.panel, "FROM dante.watch_epoch", occurrence=3) as panel:
        assert await panel.cadence() is None


async def test_offers_use_remaining_time_after_reading_the_heads(home: Scenario) -> None:
    from sqlalchemy import event

    panel = Access(home).panel
    await prepare(home)
    await offer(home)
    (visible,), _ = await panel.offers()
    engine = home.factory.kw["bind"].sync_engine

    def advance(_conn: object, _cursor: object, sql: str, *args: object) -> None:
        if "FROM dante.chat_turn" in " ".join(sql.split()):
            home.at = visible.terms.deadline - visible.terms.cadence * MIN

    event.listen(engine, "after_cursor_execute", advance)
    try:
        assert await panel.offers() == ([], None)
    finally:
        event.remove(engine, "after_cursor_execute", advance)
    assert home.at == visible.terms.deadline - visible.terms.cadence * MIN
    assert await counts(home) == (0, 0, 0)


@pytest.mark.parametrize("publish_first", [True, False])
async def test_two_workers_preserve_one_grid_across_revision_gap_and_stop(
    home: Scenario, publish_first: bool
) -> None:
    from dante.modules.watches.worker import claim

    middle = await prepare(home)
    access = Access(home)
    panel = access.panel
    query, clause = await offer(home)
    original = await panel.confirm(query, clause)
    workers = await asyncio.gather(
        *(Worker.start(home.factory, access, home.fence) for _ in range(2))
    )
    assert workers[0].identity != workers[1].identity
    for minute in (15, 30, 60, 75, 90):
        home.at = BASE + minute * MIN
        if minute == 90:
            # Keep all seven positions. The queued sixth belongs to the old revision.
            home.at -= MIN
            key = uuid7()
            update = Control(original.watch, original.revision, BASE + 110 * MIN)
            revised = await panel.control(key, update)
            assert revised.original == "REVISED"
            assert revised == await panel.control(key, update)
            home.at += MIN
        results = await asyncio.gather(*(w.run_once(MIN, access.calendar) for w in workers))
        assert results.count("ACTIVE") == results.count(None) == 1
    item = await panel.read(original.watch)
    assert (item.revision, item.last_valid, item.following, item.missed) == (
        2,
        BASE + 90 * MIN,
        BASE + 105 * MIN,
        1,
    )
    assert item.sampling is Sampling.INCOMPLETE
    await open_slot(home, middle)
    home.at = BASE + 105 * MIN
    leases = await asyncio.gather(
        *(claim(home.factory, access, w.fence, w.identity, MIN) for w in workers)
    )
    (lease,) = [v for v in leases if v]
    sample = await access.calendar.observe(lease)
    assert sample.state == "WINDOW"
    if publish_first:
        assert await finish(home.factory, access, lease, sample, access.calendar) == "PUBLISHED"
    stop_key = uuid7()
    action = Control(item.ref, item.revision)
    stop = await panel.control(stop_key, action)
    assert stop == await panel.control(stop_key, action)
    assert stop.current == ("PUBLISHED" if publish_first else "STOPPED")
    assert stop.original == ("ALREADY_TERMINAL" if publish_first else "STOPPED")
    with pytest.raises(WorkError, match="lost_claim"):
        await finish(home.factory, access, lease, sample, access.calendar)
    home.at = BASE + 120 * MIN
    assert (await panel.confirm(query, clause)).current == stop.current
    for w in workers:
        assert await w.run_once(MIN, access.calendar) is None
    final = await panel.read(original.watch)
    assert final.following is None
    assert final.deadline == BASE + 110 * MIN
    assert final.missed == (1 if publish_first else 2)
    assert final.sampling is (Sampling.PUBLISHED if publish_first else Sampling.INCOMPLETE)
    assert (final.card is not None) == publish_first
    assert await counts(home) == (1, int(publish_first), int(publish_first))
    async with home.factory.begin() as db:
        history = (await db.scalars(select(Check).order_by(Check.slot, Check.revision))).all()
        assert [(row.slot, row.state) for row in history] == [
            (1, "NO_WINDOW"),
            (2, "NO_WINDOW"),
            (3, "GAP"),
            (4, "NO_WINDOW"),
            (5, "NO_WINDOW"),
            (6, "CANCELLED"),
            (6, "NO_WINDOW"),
            (7, "WINDOW" if publish_first else "CANCELLED"),
        ]
        assert all(row.due_at == BASE + row.slot * 15 * MIN for row in history)
        assert [row.revision for row in history] == [1] * 6 + [2] * 2


async def test_unresolved_search_condition_never_reads_or_delegates(
    home: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from itertools import permutations

    from dante.modules.chat import availability as reads

    def unexpected(*args: object, **kwargs: object) -> None:
        pytest.fail("A residual condition cannot authorize calendar or model access")

    monkeypatch.setattr(reads, "assess", unexpected)
    monkeypatch.setattr(service, "prepare", unexpected)
    for parts in permutations(
        ("could you check whether", "tomorrow", "from 9 am to 11 am", "an hour free")
    ):
        for separator in (", ", "  "):
            question = separator.join(parts) + " unless it rains?"
            request = ChatSend(id=uuid4(), request=uuid4(), question=question, language="en")
            async with home.factory.begin() as db:
                result, job = await service.admit(
                    db, home.ctx.principal, request, IDLE, identity=home.ctx, watch_cadence=15
                )
                assert not job
                assert not result.timeline_changed
                row = await db.get(Turn, result.turn)
                assert row
                assert not row.charge
                assert row.availability_receipt
                detail = reads.Historical.load(row.availability_receipt)
                assert isinstance(detail.reading, LimitPart)
                assert not detail.offer
    assert await counts(home) == (0, 0, 0)
