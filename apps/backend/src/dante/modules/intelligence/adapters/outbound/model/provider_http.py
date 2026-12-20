"""Single HTTP boundary for unary model adapters. No retries, redirects or ambient proxy."""

from collections.abc import Mapping
from typing import Protocol, cast

import httpx2


class HttpResponse(Protocol):
    status_code: int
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


def client() -> AsyncHttpClient:
    return cast(
        AsyncHttpClient,
        httpx2.AsyncClient(
            transport=httpx2.AsyncHTTPTransport(retries=0, trust_env=False),
            follow_redirects=False,
            trust_env=False,
        ),
    )


async def post(
    transport: AsyncHttpClient,
    url: str,
    *,
    headers: Mapping[str, str],
    json: object,
    seconds: float,
) -> HttpResponse:
    try:
        return await transport.post(url, headers=headers, json=json, timeout=seconds)
    except httpx2.TimeoutException:
        raise TimeoutError from None
    except httpx2.HTTPError:
        raise ConnectionError from None
