"""Private first-party API cache-policy regression proofs."""

from __future__ import annotations

from typing import cast

import pytest
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from dante.bootstrap.openapi_export import openapi_document
from dante.platform.http.problem import RequestContextMiddleware


class _ResponseApp:
    def __init__(self, status: int, public: bool) -> None:
        self.status = status
        self.headers = [(b"cache-control", b"public, max-age=600")] if public else []

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        _ = scope, receive
        await send(
            {"type": "http.response.start", "status": self.status, "headers": self.headers.copy()}
        )
        await send({"type": "http.response.body", "body": b""})


def _scope(path: str) -> Scope:
    return cast(
        Scope,
        {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "server": ("dante.test", 443),
            "client": ("127.0.0.1", 54321),
            "scheme": "https",
            "method": "GET",
            "root_path": "",
            "path": path,
            "raw_path": path.encode("ascii"),
            "query_string": b"",
            "headers": [],
            "state": {"request_id": "test-request-id"},
        },
    )


async def _headers_for(
    path: str, *, root: str = "", status: int = 200, public: bool = False
) -> dict[bytes, bytes]:
    messages: list[Message] = []

    async def receive() -> Message:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: Message) -> None:
        messages.append(message)

    middleware = RequestContextMiddleware(cast(ASGIApp, _ResponseApp(status, public)))
    scope = _scope(path)
    scope["root_path"] = root
    await middleware(scope, receive, send)

    start = next(message for message in messages if message["type"] == "http.response.start")
    return dict(start["headers"])


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/chat/library",
        "/api/v1/memory/list",
        "/api/v1/notifications/badge",
        "/api/v1/suggestions/preferences",
        "/api/v1/auth/session",
        "/api/v1/temporal/timeline/window",
    ],
)
async def test_private_first_party_api_responses_are_no_store(path: str) -> None:
    headers = await _headers_for(path)

    assert headers[b"cache-control"] == b"no-store"
    assert headers[b"x-request-id"] == b"test-request-id"


@pytest.mark.asyncio
async def test_unrelated_public_path_is_not_forced_into_private_cache_policy() -> None:
    headers = await _headers_for("/health/live")

    assert b"cache-control" not in headers
    assert headers[b"x-request-id"] == b"test-request-id"


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [200, 204, 307, 400, 401, 403, 404, 422, 429, 500])
@pytest.mark.parametrize("mount", ["", "/gateway"])
async def test_sensitive_response_overrides_public_headers(status: int, mount: str) -> None:
    headers = await _headers_for(
        mount + "/api/v1/suggestions/topic", root="/gateway", status=status, public=True
    )
    assert headers[b"cache-control"] == b"no-store"
    assert headers[b"x-request-id"] == b"test-request-id"


@pytest.mark.asyncio
async def test_matching_requires_complete_path_segments() -> None:
    for path in ("/gateway/api/v1/chatty/list", "/gateway2/api/v1/chat/library"):
        headers = await _headers_for(path, root="/gateway", public=True)
        assert headers[b"cache-control"] == b"public, max-age=600"


def test_all_private_ai_operations_document_the_runtime_policy() -> None:
    families = {"chat", "memory", "notifications", "suggestions"}
    observed: set[str] = set()
    for path, operations in openapi_document()["paths"].items():
        family = path.removeprefix("/api/v1/").partition("/")[0]
        if family not in families:
            continue
        for operation in operations.values():
            if not isinstance(operation, dict) or "operationId" not in operation:
                continue
            assert operation["responses"], path
            for response in operation["responses"].values():
                headers = response["headers"]
                assert headers["Cache-Control"]["schema"]["const"] == "no-store", path
                assert headers["X-Request-ID"]["schema"]["type"] == "string", path
            observed.add(family)
    assert observed == families
