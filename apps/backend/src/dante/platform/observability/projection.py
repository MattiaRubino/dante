"""Final export boundary. Only application-owned dimensions survive SDK enrichment."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from typing import get_args

from opentelemetry.sdk.metrics.export import Histogram, Metric, MetricsData, Sum
from opentelemetry.sdk.trace import Event, ReadableSpan
from opentelemetry.sdk.util.instrumentation import InstrumentationScope
from opentelemetry.trace import SpanContext, SpanKind, Status, TraceState

from .metrics import AIStage, DependencyOutcome, ExplanationFamily, HttpOutcome, SigninOutcome

INSTRUMENTATION = "dante.platform.observability"
_METHODS = frozenset({"DELETE", "GET", "HEAD", "OPTIONS", "PATCH", "POST", "PUT", "OTHER"})
DB_OPERATIONS = frozenset({"CALL", "DELETE", "INSERT", "MERGE", "SELECT", "UPDATE", "OTHER"})
_SCOPE = InstrumentationScope(INSTRUMENTATION)
_TRACE_SCOPE = InstrumentationScope(INSTRUMENTATION, "")
_HTTP = ("http.request.method", "http.route", "http.response.status_code", "dante.outcome")
_DB = ("db.system.name", "db.operation.name", "dante.outcome")
_DEPENDENCY = ("server.address", "dante.outcome")
_METRICS: dict[str, tuple[str, tuple[str, ...]]] = {
    "http.server.request.count": ("{request}", _HTTP),
    "http.server.request.duration": ("s", _HTTP),
    "http.server.active_requests": ("{request}", ("http.request.method",)),
    "db.client.operation.count": ("{operation}", _DB),
    "db.client.operation.duration": ("s", _DB),
    "db.client.connections.usage": ("{connection}", ("state",)),
    "dante.database.readiness.checks": ("{check}", ("dante.outcome",)),
    "dante.database.readiness.duration": ("s", ("dante.outcome",)),
    "dante.auth.signin.attempts": ("{attempt}", ("dante.auth.outcome",)),
    "dante.auth.signin.duration": ("s", ("dante.auth.outcome",)),
    "dante.auth.kdf.inflight": ("{operation}", ()),
    "dante.auth.kdf.active": ("{operation}", ()),
    "dante.auth.kdf.duration": ("s", ("dante.outcome",)),
    "dante.auth.kdf.rejections": ("{operation}", ("dante.queue_state",)),
    "dante.auth.dependency.requests": ("{request}", _DEPENDENCY),
    "dante.auth.dependency.duration": ("s", _DEPENDENCY),
    "dante.ai.stage.duration": ("s", ("stage", "path")),
    "dante.personal.explanation.duration": ("s", ("family", "basis")),
}
_VALUES: dict[str, tuple[str, ...]] = {
    "db.system.name": ("postgresql",),
    "db.operation.name": tuple(DB_OPERATIONS),
    "state": ("idle", "used"),
    "dante.auth.outcome": get_args(SigninOutcome),
    "server.address": ("hibp",),
    "dante.queue_state": ("full", "timeout"),
    "stage": tuple(stage.value for stage in AIStage),
    "path": ("home",),
    "family": tuple(family.value for family in ExplanationFamily),
    "basis": ("verified", "unavailable"),
}
type CheckEvent = Callable[[str, Mapping[str, object]], bool]


def _context(value: SpanContext | None) -> SpanContext | None:
    if value is None or not value.trace_state:
        return value
    return SpanContext(
        value.trace_id, value.span_id, value.is_remote, value.trace_flags, TraceState()
    )


@dataclass(slots=True)
class Projection:
    routes: frozenset[str] = frozenset({"unmatched"})
    check_event: CheckEvent | None = None

    def _allowed(self, name: str, keys: tuple[str, ...], attrs: Mapping[str, object]) -> bool:
        if len(attrs) != len(keys):
            return False
        for key in keys:
            value = attrs.get(key)
            if key == "http.response.status_code":
                if type(value) is not int or not 100 <= value <= 599:
                    return False
                continue
            if type(value) is not str:
                return False
            if key == "http.request.method":
                if value not in _METHODS:
                    return False
            elif key == "http.route":
                if value not in self.routes:
                    return False
            elif key == "dante.outcome":
                if name.startswith("http."):
                    allowed = get_args(HttpOutcome)
                elif name.startswith("dante.auth."):
                    allowed = get_args(DependencyOutcome)
                else:
                    allowed = ("success", "error")
                if value not in allowed:
                    return False
            elif value not in _VALUES[key]:
                return False
        return True

    def _metric(self, metric: Metric) -> Metric | None:
        rule = _METRICS.get(metric.name)
        if not rule or rule[0] != metric.unit:
            return None
        data = metric.data
        if isinstance(data, Histogram) and metric.unit == "s":
            points = [
                replace(p, exemplars=())
                for p in data.data_points
                if self._allowed(metric.name, rule[1], p.attributes or {})
            ]
            if points:
                return replace(metric, description="", data=replace(data, data_points=points))
        elif isinstance(data, Sum) and metric.unit != "s":
            numbers = [
                replace(p, exemplars=())
                for p in data.data_points
                if self._allowed(metric.name, rule[1], p.attributes or {})
            ]
            if numbers:
                return replace(metric, description="", data=replace(data, data_points=numbers))
        return None

    def metrics(self, data: MetricsData) -> tuple[MetricsData, int]:
        resources = []
        discarded = 0
        for resource in data.resource_metrics:
            scopes = []
            for group in resource.scope_metrics:
                metrics = []
                for item in group.metrics:
                    clean = self._metric(item) if group.scope == _SCOPE else None
                    discarded += len(item.data.data_points)
                    if clean:
                        metrics.append(clean)
                        discarded -= len(clean.data.data_points)
                if metrics:
                    scopes.append(replace(group, metrics=metrics, schema_url=""))
            if scopes:
                resources.append(replace(resource, scope_metrics=scopes, schema_url=""))
        return MetricsData(resource_metrics=resources), discarded

    def span(self, span: ReadableSpan) -> ReadableSpan | None:
        allowed: tuple[str, ...]
        if span.instrumentation_scope != _TRACE_SCOPE:
            return None
        attrs = span.attributes or {}
        if span.kind is SpanKind.CLIENT:
            allowed = _DB[:-1]
            name = f"postgresql.{str(attrs.get('db.operation.name')).lower()}"
        elif span.kind is SpanKind.SERVER:
            allowed = _HTTP[:-1]
            name = f"{attrs.get('http.request.method')} {attrs.get('http.route')}"
        else:
            return None
        clean = {key: attrs[key] for key in allowed if key in attrs}
        if span.name != name or not self._allowed(name, allowed, clean):
            return None
        events = []
        for event in span.events:
            if event.name in (
                "dante.error",
                "dante.request_cancelled",
                "dante.unhandled_exception",
            ):
                events.append(Event(event.name, timestamp=event.timestamp))
            elif self.check_event and self.check_event(event.name, event.attributes or {}):
                events.append(event)
        return ReadableSpan(
            name,
            context=_context(span.context),
            parent=_context(span.parent),
            resource=span.resource,
            attributes=clean,
            events=events,
            kind=span.kind,
            status=Status(span.status.status_code),
            start_time=span.start_time,
            end_time=span.end_time,
            instrumentation_scope=_SCOPE,
        )
