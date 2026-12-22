"""Single HTTP boundary for unary model adapters. No retries, redirects or ambient proxy."""

from collections.abc import Mapping
from typing import Protocol, cast

import httpx2
from opentelemetry import context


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
    # Only the two qualified adapter header sets may cross this seam. Do not
    # propagate ambient baggage, trace state or an inbound request's span.
    names = {name.lower() for name in headers}
    if len(names) != len(headers) or names not in (
        {"authorization"},
        {"x-goog-api-key", "content-type", "api-revision"},
    ):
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
