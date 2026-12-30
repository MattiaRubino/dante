"""Single HTTP boundary for unary model adapters. No retries, redirects or ambient proxy."""

import asyncio
import re
from collections.abc import Mapping
from typing import Protocol, cast

import httpx2
from opentelemetry import context


class IncompleteTransferError(ConnectionError):
    """No complete unary response. Neither acceptance nor usage is proven."""


def complete_envelope(status: int, headers: Mapping[str, str]) -> bool:
    """Check HTTP metadata before interpreting any apparent terminal object."""
    if status != 200:
        return False
    media = None
    for name, value in headers.items():
        key = name.lower()
        if key == "content-range":
            return False
        if key == "content-type":
            if media is not None or "," in value:
                return False
            media = value.partition(";")[0].strip().lower()
    return media is None or media == "application/json"


def request_reference(value: object) -> str | None:
    """Optional opaque reference for reconciliation, never a diagnostics label."""
    if type(value) is str and re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", value):
        return value
    return None


class HttpResponse(Protocol):
    status_code: int

    @property
    def content(self) -> bytes: ...

    headers: Mapping[str, str]

    def json(self) -> object: ...


class AsyncHttpClient(Protocol):
    async def post(
        self,
        url: str,
        *,
        headers: Mapping[str, str],
        json: object,
        timeout: float,  # noqa: ASYNC109
    ) -> HttpResponse: ...

    async def aclose(self) -> None: ...


def _new_client() -> httpx2.AsyncClient:
    return httpx2.AsyncClient(
        transport=httpx2.AsyncHTTPTransport(retries=0, trust_env=False),
        follow_redirects=False,
        trust_env=False,
    )


def client() -> AsyncHttpClient:
    return cast(AsyncHttpClient, _new_client())


async def post_home(
    url: str, *, authorization: str, content: bytes, seconds: float, limit: int
) -> tuple[int, bytes]:
    """Send exactly the checked unary request. Never consume a rejected response body."""
    if type(content) is not bytes or not content or type(limit) is not int or limit <= 0:
        raise ValueError("Invalid transport bounds")
    token = context.attach(context.Context())
    try:
        async with (
            asyncio.timeout(seconds),
            _new_client() as transport,
            transport.stream(
                "POST",
                url,
                headers={"Authorization": authorization, "Content-Type": "application/json"},
                content=content,
                timeout=seconds,
            ) as response,
        ):
            status = response.status_code
            if not 200 <= status < 300:
                return status, b""
            if not complete_envelope(status, response.headers):
                raise IncompleteTransferError
            data = bytearray()
            try:
                async for chunk in response.aiter_bytes():
                    if len(chunk) > limit - len(data):
                        raise ConnectionError("response exceeds local limit")
                    data.extend(chunk)
            except httpx2.HTTPError:
                raise IncompleteTransferError from None
            return status, bytes(data)
    except httpx2.TimeoutException:
        raise TimeoutError from None
    except httpx2.HTTPError:
        raise ConnectionError from None
    finally:
        context.detach(token)


async def post(
    transport: AsyncHttpClient,
    url: str,
    *,
    headers: Mapping[str, str],
    json: object,
    seconds: float,
) -> HttpResponse:
    # Only the Google adapter sends a JSON object. Do not
    # propagate ambient baggage, trace state or an inbound request's span.
    names = {name.lower() for name in headers}
    if len(names) != len(headers) or names != {"x-goog-api-key", "content-type", "api-revision"}:
        raise ValueError("Unsupported outbound headers")
    token = context.attach(context.Context())
    try:
        return await transport.post(url, headers=headers, json=json, timeout=seconds)
    except httpx2.TimeoutException:
        raise TimeoutError from None
    except httpx2.HTTPError:
        raise ConnectionError from None
    finally:
        context.detach(token)
