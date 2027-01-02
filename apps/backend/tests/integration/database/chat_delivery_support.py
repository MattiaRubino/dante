"""Two synthetic authenticated web sessions on one disposable application."""

from base64 import urlsafe_b64encode
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from secrets import token_bytes
from typing import Literal
from uuid import UUID, uuid7

import httpx2
import pytest
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker
from tests.integration.database.watch_support import Scenario

from dante.auth.sessions import (
    CSRF_HEADER_NAME,
    SESSION_COOKIE_NAME,
    WEB_CLIENT_HEADER_NAME,
    WEB_CLIENT_HEADER_VALUE,
    generate_session_secret,
    session_secret_verifier,
)
from dante.bootstrap.app import create_app
from dante.context.contracts import DanteContext
from dante.modules.chat.contracts import ChatReceipt, ChatSend, ChatWindow, PresentationV1
from dante.modules.watches.runtime import WatchRuntime
from dante.platform.config.auth import AuthSettings, SmtpSecurity
from dante.platform.config.settings import Environment, Settings
from dante.platform.database.mappings.chat import ChatAttemptRow, ChatTurnRow

STRUCTURED_PROBES = (
    "natural-clocks",
    "natural-clocks-en",
    "natural-window",
    "natural-window-en",
    "natural-modal",
    "natural-modal-en",
    "natural-infix",
    "natural-infix-en",
    "natural-spaced",
    "natural-spaced-en",
    "natural-move",
    "natural-move-en",
    "natural-preference",
    "natural-preference-en",
    "natural-allocation",
    "natural-allocation-en",
    "natural-topic",
    "natural-topic-en",
    "natural-inner",
    "natural-inner-en",
    "natural-middle",
    "natural-middle-en",
    "natural-fronted",
    "natural-fronted-en",
    "natural-length",
    "natural-length-en",
    "natural-order",
    "natural-order-en",
    "natural-scope",
    "natural-scope-en",
    "natural-exception",
    "natural-exception-en",
    "availability",
    "move",
    "memory",
    "compact-window",
    "compact-window-en",
    "spoken-window",
    "spoken-window-en",
    "free-window",
    "free-window-en",
    "compound-window",
    "compound-window-en",
    "availability-en",
    "move-en",
    "memory-en",
    "exception",
    "combined",
    "week-tail",
    "week-tail-en",
    "week-middle",
    "week-middle-en",
    "combined-en",
    "duration",
    "duration-en",
    "weekly",
    "weekly-en",
    "future",
    "future-en",
    "revision",
    "revision-en",
    "free",
    "guarded",
    "guarded-en",
    "early",
    "monitor",
    "monitor-en",
    "cancel-monitor",
    "cancel-monitor-en",
    "unclear-monitor",
    "unclear-monitor-en",
    "early-en",
    "free-en",
    "exception-en",
    "remember",
    "remember-en",
    "correct",
    "correct-en",
    "busy-monitor",
    "busy-monitor-en",
    "busy-choice",
    "busy-choice-en",
    "busy-alternative",
    "busy-alternative-en",
)


def pytest_addoption(parser: pytest.Parser) -> None:
    """Registered only when this support module is explicitly loaded with -p."""
    parser.addoption(
        "--home-delivery-probe",
        choices=(
            *DIALOGUE_PROBES,
            "title",
            "title-en",
            "title-words",
            "title-words-en",
            "title-compound",
            "title-compound-en",
            *STRUCTURED_PROBES,
        ),
        default="color",
        help="Select the single fixed probe for the optional paid run.",
    )
    parser.addoption(
        "--home-delivery-openai-usd",
        choices=("0.10",),
        help="Add one paid synthetic Home delivery probe with this estimated USD ceiling.",
    )


ORIGIN = "https://dante.test"
QUESTION = "Nella frase «La mongolfiera è viola» qual è il colore? Rispondi con il solo colore."


EVIDENCE_QUESTION = (
    "Un museo ha annunciato una mostra. Un visitatore ha acquistato un biglietto. "
    "Quali affermazioni sono dimostrate? A: la mostra si è svolta. "
    "B: il visitatore ha acquistato un biglietto. C: il visitatore ha visto la mostra. "
    "Rispondi con il solo codice tra ALFA (solo A), BETA (solo B), GAMMA (solo C), DELTA (tutte)."
)


# Only these fixed synthetic messages may be sent by the manual dialogue probe.
DIALOGUE_PROBES: dict[str, tuple[str, str, Literal["it", "en"]]] = {
    "color": (QUESTION, "viola", "it"),
    "evidence": (EVIDENCE_QUESTION, "beta", "it"),
    "color-en": (
        "What color is mentioned in «La mongolfiera è viola»? Give only the color.",
        "purple",
        "it",
    ),
    "quote-en": (
        "Quote only the exact last word in «La mongolfiera è viola».",
        "viola",
        "en",
    ),
    "reply-en": (
        "Nella frase «La mongolfiera è viola» qual è il colore? Rispondi in inglese con il solo colore.",
        "purple",
        "it",
    ),
    "reply-it": (
        "What color is mentioned in «The balloon is purple»? Answer in Italian with just the color.",
        "viola",
        "en",
    ),
}


def _key() -> SecretStr:
    return SecretStr(urlsafe_b64encode(token_bytes(32)).rstrip(b"=").decode("ascii"))


async def display_plan(
    factory: async_sessionmaker[AsyncSession], ctx: DanteContext, chat: UUID, surface: UUID
) -> PresentationV1:
    """Read the real owner view and acknowledge it before another transaction changes the basis."""
    from dante.modules.chat import presentation
    from dante.modules.chat.history import window

    async with factory.begin() as db:
        page = await window(
            db,
            ctx.principal.account_ref,
            ChatWindow(id=chat),
            session=ctx.principal.auth_session_ref,
            ctx=ctx,
            surface=surface,
        )
        event = page.presentation
        assert event
    async with factory.begin() as db:
        await presentation.acknowledge(db, ctx, 3600, event)
    return event


@asynccontextmanager
async def clients(s: Scenario) -> AsyncIterator[tuple[httpx2.AsyncClient, httpx2.AsyncClient]]:
    async with clients_with_engine(s) as (a, b, _):
        yield a, b


@asynccontextmanager
async def clients_with_engine(
    s: Scenario,
    *,
    watches: WatchRuntime | None = None,
    session_seconds: int | None = None,
) -> AsyncIterator[tuple[httpx2.AsyncClient, httpx2.AsyncClient, AsyncEngine]]:
    pepper_id = "test-password-v1"
    auth = AuthSettings(
        signin_rate_capacity=100,
        signin_rate_window_seconds=60,
        canonical_web_origin=ORIGIN,
        password_current_pepper_key_id=pepper_id,
        password_peppers={pepper_id: _key()},
        csrf_key=_key(),
        signup_otp_current_key_id="test-signup-otp-v1",
        signup_otp_keys={"test-signup-otp-v1": _key()},
        smtp_host="127.0.0.1",
        smtp_port=9,
        smtp_security=SmtpSecurity.PLAIN,
        smtp_from_address="no-reply@dante.test",
        session_max_age_seconds=session_seconds or 3600,
        session_idle_timeout_seconds=session_seconds or 600,
        kdf_max_concurrency=1,
        kdf_max_queue_depth=1,
        kdf_queue_timeout_seconds=2,
        hibp_base_url="http://127.0.0.1:9",
    )
    app = create_app(
        Settings(
            env=Environment.LOCAL,
            release_sha="local",
            build_id="local",
            debug=False,
            database=s.db.runtime_settings(),
            auth=auth,
        ),
        watches=watches,
    )

    def client() -> httpx2.AsyncClient:
        return httpx2.AsyncClient(
            transport=httpx2.ASGITransport(app=app),
            base_url=ORIGIN + "/api/v1/",
            headers={
                "Origin": ORIGIN,
                "Sec-Fetch-Site": "same-origin",
                WEB_CLIENT_HEADER_NAME: WEB_CLIENT_HEADER_VALUE,
                "X-Dante-Time-Zone": "Europe/Rome",
            },
        )

    # Seed both credentials before starting the background reader. A synchronous
    # fixture insert must never wait for an account lock held by this event loop.
    sessions = (uuid7(), uuid7())
    async with client() as a, client() as b:
        with s.admin() as conn:
            for actor, session in zip((a, b), sessions, strict=True):
                secret = generate_session_secret()
                conn.execute(
                    """INSERT INTO dante.auth_session
                        (auth_session_ref,account_ref,secret_verifier,created_at,authenticated_at,
                         recent_auth_at,last_user_activity_at,expires_at)
                       VALUES (%s,%s,%s,now(),now(),now(),now(),now()+make_interval(secs => %s))""",
                    (
                        session,
                        s.ctx.principal.account_ref,
                        session_secret_verifier(secret),
                        auth.session_max_age_seconds,
                    ),
                )
                actor.cookies.set(SESSION_COOKIE_NAME, secret.get_secret_value())
        async with app.router.lifespan_context(app):
            for actor, session in zip((a, b), sessions, strict=True):
                bootstrap = await actor.get("auth/session")
                assert bootstrap.status_code == 200
                assert bootstrap.json()["auth_session_ref"] == str(session)
                actor.headers[CSRF_HEADER_NAME] = bootstrap.json()["csrf_token"]
            assert a.headers[CSRF_HEADER_NAME] != b.headers[CSRF_HEADER_NAME]
            yield a, b, app.state.database_runtime.engine


async def lose_response(client: httpx2.AsyncClient, path: str, body: dict[str, object]) -> None:
    """Drop delivery after the server returns. Neither caller can use the receipt."""

    async def drop(response: httpx2.Response) -> None:
        assert response.status_code == 200, response.status_code
        raise httpx2.ReadError("synthetic lost delivery", request=response.request)

    hooks = client.event_hooks["response"]
    hooks.append(drop)
    try:
        with pytest.raises(httpx2.ReadError, match="synthetic lost delivery"):
            await client.post(path, json=body)
    finally:
        hooks.remove(drop)


async def replay_dialogue(
    s: Scenario, client: httpx2.AsyncClient, chat: UUID, head: UUID, *, probe: str
) -> ChatAttemptRow:
    query, answer, language = DIALOGUE_PROBES[probe]
    q = ChatSend(
        id=chat, request=uuid7(), head=head, parent=head, question=query, language=language
    )
    body = q.model_dump(mode="json")
    await lose_response(client, "chat/send", body)
    # A recovered send must be observable without generating a second answer.
    window = await client.post("chat/window", json={"id": str(chat)})
    assert window.status_code == 200
    assert window.headers["X-Dante-Chat-Outcome"] == "1"
    recovered = await client.post("chat/outcome", json={"id": str(chat), "request": str(q.request)})
    assert recovered.status_code == 200
    outcome = recovered.json()
    assert outcome["turn_state"] == "completed"
    assert outcome["turn"] == window.json()["head"]
    assert outcome["request"] == str(q.request)
    assert not outcome["sync"]
    assert answer not in recovered.text.lower()
    retry = await client.post("chat/send", json=body)
    assert retry.status_code == 200
    receipt = ChatReceipt.model_validate(retry.json())
    assert receipt.state == "completed"
    assert receipt.turn
    assert outcome["turn"] == str(receipt.turn)
    assert not receipt.timeline_changed
    assert answer not in retry.text.lower()
    changed = await client.post("chat/send", json={**body, "question": "Qual era la frase?"})
    assert changed.status_code == 409
    page = await client.post("chat/window", json={"id": str(chat)})
    assert page.status_code == 200
    assert page.json()["head"] == str(receipt.turn)
    delivered = page.json()["turns"][-1]["answer"].strip()
    if probe == "quote-en":
        # A quotation may be delimited. Its contents must match the source exactly.
        assert delivered in {answer, f"«{answer}»", f'"{answer}"', f"\u201c{answer}\u201d"}
    else:
        assert delivered.lower().rstrip(".") == answer
    async with s.factory.begin() as db:
        (turn,) = await db.scalars(select(ChatTurnRow).where(ChatTurnRow.request_ref == q.request))
        assert turn.turn_ref == receipt.turn
        (attempt,) = await db.scalars(
            select(ChatAttemptRow).where(ChatAttemptRow.turn_ref == receipt.turn)
        )
        assert attempt.outcome == "completed"
        assert 0 < attempt.charge == turn.charge <= turn.reserved
        return attempt
