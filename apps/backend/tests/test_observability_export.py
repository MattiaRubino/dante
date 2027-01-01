"""Real loopback OTLP messages and loss accounting under backpressure."""

from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Event, Thread
from typing import override
from uuid import uuid4

import pytest
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.proto.collector.metrics.v1.metrics_service_pb2 import ExportMetricsServiceRequest
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.trace import SpanKind, Status, StatusCode
from tooling.ai_lab.service_series import qualify

from dante.modules.chat.diagnostics import (
    Checkpoint,
    Signal,
    checkpoint,
    exportable_event,
    measure,
    record,
)
from dante.modules.intelligence.application.service_inventory import (
    Acceptance,
    Completion,
    Destination,
    Family,
    Outstanding,
    Stock,
    Terminal,
    inventory,
)
from dante.modules.intelligence.application.service_report import (
    Exclusion,
    Finding,
    Obligation,
    Stage,
    cohorts,
)
from dante.platform.config.observability import ObservabilitySettings
from dante.platform.observability.metrics import (
    AIStage,
    AIStageTelemetry,
    ExplanationFamily,
    ExplanationTelemetry,
)
from dante.platform.observability.runtime import ObservabilityRuntime, create_observability_runtime

MARKER = "synthetic-private-description"


class Collector:
    def __init__(self) -> None:
        self.received: list[tuple[str, bytes]] = []
        self.status = 200
        self.endpoint = ""
        self.entered = Event()
        self.release = Event()
        self.release.set()

    def runtime(self, *, sample: float = 1.0) -> ObservabilityRuntime:
        return create_observability_runtime(
            settings=ObservabilitySettings(
                enabled=True,
                otlp_http_endpoint=self.endpoint,
                trace_sample_ratio=sample,
                span_max_queue_size=128,
                span_max_export_batch_size=1,
                metric_export_interval_seconds=300,
            ),
            environment="local",
            release_sha="local",
            build_id="local",
        )


@pytest.fixture
def collector() -> Iterator[Collector]:
    sink = Collector()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            data = self.rfile.read(int(self.headers["Content-Length"]))
            sink.received.append((self.path, data))
            if self.path == "/v1/traces":
                sink.entered.set()
                sink.release.wait(5)
            self.send_response(sink.status)
            self.end_headers()
            if sink.status != 200:
                self.wfile.write(MARKER.encode())

        @override
        def log_message(self, format: str, *args: object) -> None:
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        sink.endpoint = f"http://127.0.0.1:{server.server_port}"
        thread = Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        try:
            yield sink
        finally:
            sink.release.set()
            server.shutdown()
            thread.join(2)


@pytest.mark.asyncio
async def test_real_wire_excludes_unapproved_resource_span_event_and_metric_fields(
    collector: Collector, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OTEL_RESOURCE_ATTRIBUTES", f"extra={MARKER}")
    runtime = collector.runtime()
    token = runtime.database.start_operation("SELECT")
    token.span.set_attribute("extra", MARKER)
    token.span.add_event("unapproved", {"text": MARKER})
    runtime.database.finish_operation(token, failed=False)
    runtime.tracer.start_span(MARKER).end()
    runtime.meter.create_counter("foreign").add(1, {"label": MARKER})
    runtime.database.complete_operation(operation=MARKER, outcome="success", duration=0.1)
    await runtime.aclose()
    messages = b"".join(payload for _, payload in collector.received)
    assert b"postgresql.select" in messages
    assert b"db.client.operation.duration" in messages
    assert MARKER.encode() not in messages
    assert b"foreign" not in messages
    assert b"unapproved" not in messages
    health = runtime.health.snapshot()
    assert health.offered == 2
    assert health.excluded == health.excluded_events == health.successful == 1
    assert health.excluded_points >= 3
    assert health.unaccounted == 0


@pytest.mark.asyncio
async def test_real_wire_preserves_the_home_catalog_and_all_platform_instruments(
    collector: Collector,
) -> None:
    runtime = collector.runtime()
    runtime.projection.check_event = exportable_event
    path = "/api/{item}"
    runtime.projection.routes = frozenset({path})
    runtime.http.change_active(1, method="GET")
    runtime.http.complete(method="GET", route=path, status_code=200, duration=0.1)
    runtime.http.complete(method="GET", route="/" + MARKER, status_code=200, duration=0.1)
    runtime.auth.record_signin("success", duration=0.1)
    runtime.auth.change_kdf_inflight(1)
    runtime.auth.change_kdf_active(1)
    runtime.auth.record_kdf(duration=0.1, outcome="success")
    runtime.auth.record_kdf_rejection(queue_state="full")
    runtime.auth.record_dependency("hibp", outcome="timeout", duration=0.1)
    runtime.database.change_pool(1)
    runtime.database.record_readiness(ready=True, duration=0.1)
    with runtime.tracer.start_as_current_span(
        "GET " + path,
        kind=SpanKind.SERVER,
        attributes={
            "http.request.method": "GET",
            "http.route": path,
            "http.response.status_code": 200,
        },
    ) as span:
        span.set_status(Status(StatusCode.ERROR, MARKER))
        span.add_event("chat.turn.duration", {"outcome": "acquire", "duration_ms": MARKER})
        span.add_event("chat.authority.context", {"outcome": "allowed", "extra": MARKER})
        span.add_event("dante.error", {"exception.type": MARKER})
        record(Signal.READ)
        for point in Checkpoint:
            checkpoint(point, estimated=27, observed=25, parts=3)
        with measure(AIStage.ACQUIRE, AIStageTelemetry(runtime.meter)):
            explanation = ExplanationTelemetry(runtime.meter)
            for family in ExplanationFamily:
                explanation.record(family, True, 0.1)
                explanation.record(family, False, 0.2)
    await runtime.aclose()
    messages = b"".join(payload for _, payload in collector.received)
    assert MARKER.encode() not in messages
    traces = b"".join(payload for kind, payload in collector.received if kind == "/v1/traces")
    assert traces.count(b"chat.turn.checkpoint") == len(Checkpoint)
    # Inspect the actual exported histogram, not strings from unrelated instruments.
    observed = set()
    for path_seen, payload in collector.received:
        if path_seen != "/v1/metrics":
            continue
        batch = ExportMetricsServiceRequest.FromString(payload)
        for resource in batch.resource_metrics:
            for scope in resource.scope_metrics:
                for metric in scope.metrics:
                    if metric.name != "dante.personal.explanation.duration":
                        continue
                    assert metric.unit == "s"
                    for point in metric.histogram.data_points:
                        labels = {a.key: a.value.string_value for a in point.attributes}
                        assert set(labels) == {"family", "basis"}
                        assert point.count == 1
                        assert point.sum == (0.1 if labels["basis"] == "verified" else 0.2)
                        assert not any(e.trace_id or e.span_id for e in point.exemplars)
                        observed.add((labels["family"], labels["basis"]))
    assert observed == {
        (family.value, basis)
        for family in ExplanationFamily
        for basis in ("verified", "unavailable")
    }
    for name in (
        "GET " + path,
        "chat.authority.context",
        "chat.turn.duration",
        "dante.error",
        "http.server.active_requests",
        "http.server.request.count",
        "http.server.request.duration",
        "dante.auth.signin.attempts",
        "dante.auth.signin.duration",
        "dante.auth.kdf.inflight",
        "dante.auth.kdf.active",
        "dante.auth.kdf.duration",
        "dante.auth.kdf.rejections",
        "dante.auth.dependency.requests",
        "dante.auth.dependency.duration",
        "db.client.connections.usage",
        "dante.database.readiness.checks",
        "dante.database.readiness.duration",
        "dante.ai.stage.duration",
        "dante.personal.explanation.duration",
    ):
        assert name.encode() in messages
    assert runtime.health.snapshot().excluded_events == 2


def _operation(runtime: ObservabilityRuntime) -> None:
    token = runtime.database.start_operation("UPDATE")
    runtime.database.finish_operation(token, failed=True)


@pytest.mark.asyncio
async def test_rejected_otlp_batches_are_counted_without_logging_the_remote_body(
    collector: Collector,
    capsys: pytest.CaptureFixture[str],
) -> None:
    collector.status = 400
    runtime = collector.runtime()
    _operation(runtime)
    await runtime.aclose()
    health = runtime.health.snapshot()
    assert health.offered == health.failed == 1
    assert health.successful == health.unaccounted == 0
    assert (
        health.metric_failures == sum(kind == "/v1/metrics" for kind, _ in collector.received) > 0
    )
    captured = capsys.readouterr()
    assert MARKER not in captured.out + captured.err
    assert "observability.delivery_loss" in captured.out


@pytest.mark.asyncio
async def test_sampling_off_does_not_count_as_queue_loss_or_disable_metrics(
    collector: Collector,
) -> None:
    runtime = collector.runtime(sample=0)
    _operation(runtime)
    await runtime.aclose()
    health = runtime.health.snapshot()
    assert health.offered == health.unaccounted == 0
    assert {kind for kind, _ in collector.received} == {"/v1/metrics"}


@pytest.mark.asyncio
async def test_saturated_real_queue_reports_only_final_unaccounted_spans(
    collector: Collector,
) -> None:
    collector.release.clear()
    runtime = collector.runtime()
    try:
        _operation(runtime)
        assert collector.entered.wait(2)
        for _ in range(153):
            _operation(runtime)
        assert runtime.health.snapshot().unaccounted is None
    finally:
        collector.release.set()
        await runtime.aclose()
    health = runtime.health.snapshot()
    assert health.offered == 154
    assert health.failed == health.excluded == 0
    assert health.successful == sum(kind == "/v1/traces" for kind, _ in collector.received) == 129
    assert health.unaccounted == 25


@pytest.mark.asyncio
async def test_failed_flush_cannot_skip_other_shutdown_steps(
    monkeypatch: pytest.MonkeyPatch, collector: Collector
) -> None:
    runtime = collector.runtime()
    _operation(runtime)

    def interrupted(*, timeout_millis: int) -> bool:
        raise RuntimeError(MARKER)

    monkeypatch.setattr(runtime.tracer_provider, "force_flush", interrupted)
    await runtime.aclose()
    await runtime.aclose()
    assert runtime.health.snapshot().shutdown_failures == 1
    assert runtime.health.snapshot().unaccounted is None
    assert {kind for kind, _ in collector.received} == {"/v1/traces", "/v1/metrics"}


def test_closed_cut_preserves_original_counters_and_owner_stock_on_the_wire(
    collector: Collector,
) -> None:
    start = datetime(2026, 1, 1, tzinfo=UTC)
    deadline = start + timedelta(seconds=30)
    end = deadline + timedelta(seconds=40)
    identity = uuid4()
    work = Terminal(identity, Family.CHANGE, Completion.COMPLETED, deadline)
    dispatch = Terminal(identity, Destination.MODEL, Acceptance.UNCERTAIN, deadline)
    stock = inventory(
        (work, dispatch, work, dispatch),
        [
            Stock(identity, Family.CHANGE, kind, start, 1, deadline, True)
            for kind in (Outstanding.EFFECT, Outstanding.PROJECTION, Outstanding.UNSETTLED)
        ],
        start=start,
        end=end,
        as_of=end,
        age_limit=end - start,
        complete=True,
        heartbeat=True,
    )
    promise = Obligation(identity, uuid4(), Stage.PUBLICATION, deadline)
    history = cohorts(
        (promise, replace(promise, occasion=uuid4(), excluded=Exclusion.STOPPED)),
        (Finding(promise, 1, end, start),),
        stage=Stage.PUBLICATION,
        start=start,
        recent=deadline,
        end=end,
        as_of=end,
        complete=True,
        heartbeat=True,
    )
    assert history.revised.timely == 1
    reader = PeriodicExportingMetricReader(
        OTLPMetricExporter(endpoint=collector.endpoint + "/v1/metrics"),
        export_interval_millis=300000,
    )
    provider = MeterProvider(
        metric_readers=[reader],
        resource=Resource({"service.name": "local"}),
        shutdown_on_exit=False,
    )
    try:
        meter = provider.get_meter("offline")
        for invalid in (
            replace(stock, complete=False),
            replace(stock, check_observer=True),
            replace(stock, as_of=end + timedelta(seconds=1)),
            replace(stock, attempts=stock.attempts * 2),
        ):
            with pytest.raises(
                ValueError, match=r"unqualified_inventory|unqualified_history|invalid_point"
            ):
                qualify(meter, invalid, (history,))
        with pytest.raises(ValueError, match="unqualified_history"):
            qualify(meter, stock, (replace(history, initial=None),))
        with pytest.raises(ValueError, match="invalid_point"):
            qualify(meter, stock, (history, history))
        provider.force_flush()
        assert not collector.received
        qualify(meter, stock, (history,))
        AIStageTelemetry(meter).record(AIStage.ACQUIRE, 200_000_000)
        for _ in range(2):
            provider.force_flush()
        assert len(collector.received) == 2
        for path, data in collector.received:
            assert path == "/v1/metrics"
            assert str(identity).encode() not in data
            assert identity.bytes not in data
            request = ExportMetricsServiceRequest.FromString(data)
            metrics = request.resource_metrics[0].scope_metrics[0].metrics
            actual = {}
            for metric in metrics:
                kind = metric.WhichOneof("data")
                if kind == "sum":
                    assert metric.sum.is_monotonic
                for point in getattr(metric, kind).data_points:
                    labels = tuple(sorted((a.key, a.value.string_value) for a in point.attributes))
                    key = (metric.name, kind, metric.unit, labels)
                    assert key not in actual
                    if kind == "histogram":
                        assert point.count == 1
                        actual[key] = point.sum
                    else:
                        actual[key] = getattr(point, point.WhichOneof("value"))
            expected: dict[tuple[str, str, str, tuple[tuple[str, str], ...]], float] = {
                (
                    "dante.ai.work.completed",
                    "sum",
                    "1",
                    (("family", "change"), ("outcome", "completed")),
                ): 1,
                (
                    "dante.ai.dispatch.attempts",
                    "sum",
                    "1",
                    (("acceptance", "uncertain"), ("destination", "model")),
                ): 1,
                (
                    "dante.ai.effect.unresolved",
                    "gauge",
                    "1",
                    (("age", "older"), ("family", "change")),
                ): 1,
                (
                    "dante.ai.resources.held",
                    "gauge",
                    "1",
                    (("age", "older"), ("family", "change"), ("state", "unsettled")),
                ): 1,
                ("dante.ai.projection.lag", "gauge", "s", (("family", "change"),)): 70,
                (
                    "dante.ai.stage.duration",
                    "histogram",
                    "s",
                    (("path", "home"), ("stage", "acquire")),
                ): 0.2,
                **{
                    (
                        "dante.ai.promise.due",
                        "sum",
                        "1",
                        (("outcome", outcome), ("stage", "publication")),
                    ): int(outcome in {"unknown", "stopped"})
                    for outcome in ("unknown", "stopped", "timely", "late", "missed")
                },
            }
            assert actual == expected
    finally:
        provider.shutdown()
