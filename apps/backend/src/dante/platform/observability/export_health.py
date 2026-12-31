"""Bounded local delivery counters, independent of the queue they observe."""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from threading import Lock
from typing import Any, override

from opentelemetry.sdk.metrics.export import MetricExporter, MetricExportResult, MetricsData
from opentelemetry.sdk.trace import ReadableSpan
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SpanExporter, SpanExportResult

from .projection import Projection


@dataclass(slots=True)
class Snapshot:
    offered: int = 0
    excluded: int = 0
    excluded_events: int = 0
    excluded_points: int = 0
    successful: int = 0
    failed: int = 0
    metric_failures: int = 0
    setup_failures: int = 0
    shutdown_failures: int = 0
    shutdown_timeouts: int = 0
    drained: bool = False

    @property
    def unaccounted(self) -> int | None:
        """Only after drain. In-flight spans cannot be classified as dropped."""
        if not self.drained or self.shutdown_timeouts:
            return None
        return self.offered - self.excluded - self.successful - self.failed


class ExportHealth:
    def __init__(self) -> None:
        self._lock = Lock()
        self._state = Snapshot()

    def snapshot(self) -> Snapshot:
        with self._lock:
            return replace(self._state)

    def update(self, **increments: int) -> None:
        with self._lock:
            for field, amount in increments.items():
                setattr(self._state, field, getattr(self._state, field) + amount)

    def drained(self) -> None:
        with self._lock:
            self._state.drained = True


class ProjectedBatch(BatchSpanProcessor):
    def __init__(
        self, exporter: SpanExporter, health: ExportHealth, projection: Projection, **settings: Any
    ) -> None:
        super().__init__(exporter, **settings)
        self.health = health
        self.projection = projection

    @override
    def on_end(self, span: ReadableSpan) -> None:
        if not span.context or not span.context.trace_flags.sampled:
            return
        try:
            projected = self.projection.span(span)
        except Exception:  # noqa: BLE001 - malformed span
            self.health.update(offered=1, excluded=1)
            return
        try:
            if projected is None:
                self.health.update(offered=1, excluded=1)
                return
            self.health.update(offered=1, excluded_events=len(span.events) - len(projected.events))
            super().on_end(projected)
        except Exception:  # noqa: BLE001 - malformed diagnostics never change the request
            self.health.update(failed=1)


class ObservedSpans(SpanExporter):
    def __init__(self, exporter: SpanExporter, health: ExportHealth) -> None:
        self.exporter = exporter
        self.health = health

    @override
    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        try:
            result = self.exporter.export(spans)
        except Exception:  # noqa: BLE001 - isolate transport errors
            result = SpanExportResult.FAILURE
        if result is SpanExportResult.SUCCESS:
            self.health.update(successful=len(spans))
        else:
            self.health.update(failed=len(spans))
        return result

    @override
    def shutdown(self) -> None:
        self.exporter.shutdown()

    @override
    def force_flush(self, timeout_millis: int = 30000) -> bool:
        return self.exporter.force_flush(timeout_millis)


class ObservedMetrics(MetricExporter):
    def __init__(
        self, exporter: MetricExporter, health: ExportHealth, projection: Projection
    ) -> None:
        super().__init__()
        self.exporter = exporter
        self.health = health
        self.projection = projection

    @override
    def export(
        self, metrics_data: MetricsData, timeout_millis: float = 10000, **kwargs: Any
    ) -> MetricExportResult:
        try:
            projected, discarded = self.projection.metrics(metrics_data)
            if discarded:
                self.health.update(excluded_points=discarded)
            if not projected.resource_metrics:
                return MetricExportResult.SUCCESS
            result = self.exporter.export(projected, timeout_millis=timeout_millis, **kwargs)
        except Exception:  # noqa: BLE001 - isolate transport errors
            result = MetricExportResult.FAILURE
        if result is not MetricExportResult.SUCCESS:
            self.health.update(metric_failures=1)
        return result

    @override
    def shutdown(self, timeout_millis: float = 30000, **kwargs: Any) -> None:
        self.exporter.shutdown(timeout_millis=timeout_millis, **kwargs)

    @override
    def force_flush(self, timeout_millis: float = 10000) -> bool:
        return self.exporter.force_flush(timeout_millis)
