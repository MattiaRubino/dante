"""Operator-only daily OpenAI costs. Synthetic transport, no live keys or user content."""

import json
import sys
from datetime import UTC, datetime, timedelta
from time import monotonic
from typing import Any

import httpx2
import pytest
from tooling import openai_costs as costs

FIRST = datetime(2026, 12, 1, tzinfo=UTC)
NOW = FIRST + timedelta(days=8)
PROJECT = "proj_synthetic-1"


def _day(offset: int, value: Any = 1) -> dict[str, Any]:
    start = int(FIRST.timestamp()) + offset * 86400
    return {
        "object": "bucket",
        "start_time": start,
        "end_time": start + 86400,
        "results": [
            {
                "object": "organization.costs.result",
                "project_id": PROJECT,
                "line_item": None,
                "amount": {"value": value, "currency": "usd"},
                "list_amount": {"value": 77, "currency": "usd"},
            }
        ],
    }


def _page(*days: dict[str, Any], cursor: str | None = None) -> bytes:
    return json.dumps(
        {"object": "page", "has_more": cursor is not None, "next_page": cursor, "data": days}
    ).encode()


def _read(*pages: bytes, days: int = 1) -> costs.ProjectCosts:
    replies = iter(pages)
    return costs.collect(
        PROJECT,
        FIRST.date(),
        (FIRST + timedelta(days=days)).date(),
        now=NOW,
        fetch=lambda _: next(replies),
    )


def test_closed_scope_preserves_daily_costs_exactly_across_page_order() -> None:
    calls: list[dict[str, str]] = []
    replies = iter([_page(_day(1, 1e-9), cursor="opaque+/="), _page(_day(0, 0.12))])

    def fetch(args: dict[str, str]) -> bytes:
        calls.append(args)
        return next(replies)

    end = FIRST + timedelta(days=2)
    result = costs.collect(PROJECT, FIRST.date(), end.date(), now=end, fetch=fetch)
    assert result.amounts == (120_000_000, 1)
    assert result.amount == 120_000_001
    assert result == _read(_page(_day(0, 0.12), _day(1, 1e-9)), days=2)
    assert result.reference != _read(_page(_day(0, 1e-9), _day(1, 0.12)), days=2).reference
    assert calls[0] == {
        "start_time": str(int(FIRST.timestamp())),
        "end_time": str(int(end.timestamp())),
        "bucket_width": "1d",
        "project_ids[]": PROJECT,
        "group_by[]": "project_id",
        "limit": "180",
    }
    assert calls[1] == {**calls[0], "page": "opaque+/="}
    assert PROJECT not in repr(result)
    assert _read(_page(_day(0, 0))).amount == 0
    exact = _page(_day(0, 123)).replace(b'"value": 123', b'"value": 123456789.123456789')
    assert _read(exact).amount == 123456789123456789


@pytest.mark.parametrize("value", [None, True, "1", float("inf"), -1, 1e-10])
def test_unqualified_amount_is_never_zero_or_rounded(value: object) -> None:
    with pytest.raises(costs.CostsError):
        _read(_page(_day(0, value)))


def test_wrong_owner_missing_days_and_ambiguous_documents_are_rejected() -> None:
    day = _day(0)
    row = day["results"][0]
    valid = _page(day)
    for bad in [
        valid.replace(b'"value": 1', b'"value": 1, "value": 1'),
        valid.replace(b'"value": 1', b'"value": 1e9999'),
        valid.replace(b'"has_more": false', b'"has_more": 0'),
        valid.replace(b'"next_page": null', b'"next_page": "more"'),
        valid.replace(b'"usd"', b'"eur"'),
        valid.replace(b'"bucket"', b'"page"'),
        _page(),
        _page(_day(-1)),
        _page(_day(1)),
        _page(day, day),
        _page({**day, "results": []}),
        _page({**day, "results": [row, row]}),
        _page({**day, "end_time": day["end_time"] - 1}),
        _page({**day, "start_time": float(day["start_time"])}),
        _page({**day, "results": [{**row, "project_id": "proj_other"}]}),
        _page({**day, "results": [{**row, "line_item": "extra"}]}),
        _page({**day, "results": [{**row, "object": "organization.usage.completions.result"}]}),
        _page(day, cursor="more"),
        b"\xff",
        b"[]" * 150000,
    ]:
        with pytest.raises(costs.CostsError):
            _read(bad)
    with pytest.raises(costs.CostsError, match="incomplete_period"):
        _read(valid, days=2)
    with pytest.raises(costs.CostsError, match="invalid_cursor"):
        _read(_page(day, cursor="x"), _page(_day(1), cursor="x"), days=3)
    with pytest.raises(costs.CostsError, match="unexpected_day"):
        _read(_page(day, cursor="x"), valid, days=2)


def test_invalid_or_open_period_makes_no_request() -> None:
    for project, start, end in [
        (PROJECT, FIRST, FIRST),
        (PROJECT, FIRST, NOW + timedelta(days=1)),
        ("", FIRST, NOW),
        ("proj_one&project_ids[]=two", FIRST, NOW),
    ]:
        with pytest.raises(costs.CostsError, match="invalid_scope"):
            costs.collect(
                project, start.date(), end.date(), now=NOW, fetch=lambda _: pytest.fail("contact")
            )


def test_operator_transport_does_not_redirect_or_release_partial_results() -> None:
    requests = []
    replies = iter(
        [
            (200, _page(_day(0))),
            (302, b""),
            (403, b"private"),
            (200, b"x" * 262145),
        ]
    )

    def respond(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        assert request.method == "GET"
        assert request.url.host == "api.openai.com"
        assert request.url.path == "/v1/organization/costs"
        assert request.headers["Authorization"] == "Bearer synthetic"
        code, raw = next(replies)
        return httpx2.Response(
            code,
            content=raw,
            headers={"content-type": "application/json", "location": "https://example.invalid/"},
        )

    with httpx2.Client(transport=httpx2.MockTransport(respond), follow_redirects=False) as client:
        deadline = monotonic() + 10
        assert costs._read(client, "synthetic", {}, deadline) == _page(_day(0))
        for failure in ("costs_unavailable", "costs_access_denied", "response_limit"):
            with pytest.raises(costs.CostsError, match=failure):
                costs._read(client, "synthetic", {}, deadline)
        with pytest.raises(costs.CostsError, match="deadline"):
            costs._read(client, "synthetic", {}, 0)
    assert len(requests) == 4


def test_operator_cli_never_uses_the_model_key(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["costs", "--start", "2026-12-01", "--end", "2026-12-02"])
    monkeypatch.setenv("OPENAI_API_KEY", "model-only")
    monkeypatch.delenv("OPENAI_ADMIN_KEY", raising=False)
    monkeypatch.setenv("DANTE_OPENAI_COSTS_PROJECT_ID", PROJECT)
    monkeypatch.setattr(costs, "_read", lambda *args: pytest.fail("contact"))
    assert costs.main() == 2
    assert "BLOCKED_ENV" in capsys.readouterr().err
    monkeypatch.setenv("OPENAI_ADMIN_KEY", "admin-only")
    monkeypatch.setattr(costs, "_read", lambda *args: _page(_day(0, 0.23)))
    assert costs.main() == 0
    output = capsys.readouterr()
    assert json.loads(output.out)["amount"] == 230_000_000
    assert not output.err
    assert all(item not in output.out for item in (PROJECT, "admin-only", "model-only"))
