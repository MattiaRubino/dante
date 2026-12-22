"""Private panel across native placements, turn retirement and worker restarts."""

from datetime import datetime, timedelta, tzinfo
from typing import Any
from uuid import uuid4, uuid7

import pytest
import pytest_asyncio
from sqlalchemy import func, select
from tests.integration.database.watch_support import BASE, MIN, SPEC, Scenario
from tests.integration.database.watch_support import scene as scene
from tests.integration.temporal.support.life_area import ensure_test_life_area

from dante.modules.chat import service
from dante.modules.chat.contracts import ChatOutcomeQuery, ChatSend, ReadPart, WatchPart
from dante.modules.chat.history import outcome
from dante.modules.temporal import availability
from dante.modules.temporal.activity import TemporalActivityApplication
from dante.modules.temporal.schedule import AbsoluteIntervalPlacement
from dante.platform.database.mappings.watches import PrivateWatchRow as Watch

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
