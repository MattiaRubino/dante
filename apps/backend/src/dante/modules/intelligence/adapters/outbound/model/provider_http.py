"""Single HTTP boundary for unary model adapters. No retries, redirects or ambient proxy."""

import asyncio
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, version
from time import time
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


class UnqualifiedTransportError(ValueError):
    """No bytes sent. Existing accounting evidence is still readable."""


def _core_version() -> str | None:
    try:
        return version("httpcore2")
    except PackageNotFoundError:
        return None


# Effective UAT transport, independently reviewed against the locked build.
# No OpenAI SDK runs on this path. A change reopens both qualification and cost.
_CORE = _core_version()
_RETRIES = 0
_REVIEW = "DANTE_UAT_CHAT_TRANSPORT_REVIEW"


@dataclass(frozen=True, slots=True, repr=False)
class ReviewWindow:
    raw: str
    issued: int
    expires: int

    @classmethod
    def load(cls) -> ReviewWindow | None:
        raw = os.getenv(_REVIEW, "")
        if not raw:
            return None
        match = re.fullmatch(
            r"home-http-v1:[0-9a-f]{64}:([1-9][0-9]{0,11}):([1-9][0-9]{0,11})", raw
        )
        if not match:
            return cls(raw, 0, 0)
        return cls(raw, int(match[1]), int(match[2]))


_WINDOW = ReviewWindow.load()


def home_qualified() -> bool:
    # The optional dated evidence only narrows the existing UAT approval.
    # A running deployment cannot silently lose, replace or renew it.
    if (
        getattr(httpx2, "__version__", None) != "2.12.0"
        or _CORE != "2.12.0"
        or type(_RETRIES) is not int
        or _RETRIES != 0
    ):
        return False
    current = os.getenv(_REVIEW, "")
    if _WINDOW is None:
        return not current
    return current == _WINDOW.raw and _WINDOW.issued <= time() < _WINDOW.expires


def _new_client() -> httpx2.AsyncClient:
    if type(_RETRIES) is not int or _RETRIES != 0:
        raise UnqualifiedTransportError
    return httpx2.AsyncClient(
        transport=httpx2.AsyncHTTPTransport(retries=_RETRIES, trust_env=False),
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
        async with asyncio.timeout(seconds), _new_client() as transport:
            if not home_qualified():
                raise UnqualifiedTransportError
            async with transport.stream(
                "POST",
                url,
                headers={"Authorization": authorization, "Content-Type": "application/json"},
                content=content,
                timeout=seconds,
            ) as response:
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
