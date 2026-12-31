"""Home authority signals. Only catalogued facts can cross this boundary."""

import logging
from collections import Counter
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from enum import Enum
from threading import Lock
from time import monotonic_ns

from opentelemetry import trace

from dante.modules.intelligence.application.private_read import ReadDecision, ReadReason
from dante.modules.intelligence.contracts.policy import PolicyBoundary, PolicyDecisionOutcome
from dante.modules.intelligence.home_gateway import known_policy
from dante.platform.observability.logging import log_event
from dante.platform.observability.metrics import AIStage, AIStageTelemetry
from dante.platform.observability.phases import Axis
from dante.platform.observability.phases import observe as phase_signal

_LOG = logging.getLogger(__name__)


class Signal(Enum):
    REJECTED = ("identity", "denied")
    READ = ("context", "allowed")
    USED = ("context", "used")
    FAILED = ("context", "failed")
    WITHHELD = ("publication", "denied")
    RELEASE = ("publication", "allowed")
    REPLAY = ("admission", "replay")
    CONTINUE = ("admission", "continuation")
    UNRESOLVED = ("admission", "unresolved")
    CHARGE_RECEIPT = ("receipt", "charge_reconciled")
    CHARGE_REPLAY = ("receipt", "charge_replayed")
    CHANGE_RECEIPT = ("receipt", "timeline_changed")
    STALE = ("dispatch", "denied")
    UNDISPATCHED = ("dispatch", "not_sent")
    POSSIBLE = ("dispatch", "possible")
    ESTABLISHED = ("dispatch", "established")
    REDUCED = ("context", "bounded")
    FULL = ("context", "complete_view")
    STOPPED = ("publication", "stopped")
    P2_UNAVAILABLE = ("interpretation", "unavailable")
    P2_REFUSED = ("interpretation", "refused")
    P2_INCOMPLETE = ("interpretation", "incomplete")
    P2_MALFORMED = ("interpretation", "invalid_response")
    P2_STALE = ("interpretation", "stale")
    P2_INVALID = ("interpretation", "invalid_proposal")
    P2_CONFLICT = ("interpretation", "owner_rejected")
    P2_MATCH = ("interpretation", "reconciled")


class Loss(Enum):
    METRIC = "metric"
    LOG = "log"
    TRACE = "trace"
    OVERFLOW = "overflow"
    UNSUPPORTED = "unsupported"
    POLICY = "policy"


_losses: Counter[Loss] = Counter()
_lock = Lock()


def _lost(kind: Loss) -> None:
    # Never report a broken sink to itself. No exception, subject or supplied label.
    with _lock:
        _losses[kind] += 1


def diagnostic_losses() -> dict[str, int]:
    """Process-local totals, independent of sampling and exporter availability."""
    with _lock:
        return {kind.value: _losses[kind] for kind in Loss}


def _log(logger: logging.Logger, name: str, fields: dict[str, str]) -> None:
    try:
        log_event(logger, logging.INFO, name, fields=fields)
    except Exception:  # noqa: BLE001 - optional sink, not the domain transaction
        _lost(Loss.LOG)


def _trace(name: str, fields: dict[str, str]) -> None:
    try:
        span = trace.get_current_span()
        if span.is_recording():
            before = getattr(span, "dropped_events", 0)
            span.add_event(name, fields)
            if getattr(span, "dropped_events", 0) > before:
                _lost(Loss.OVERFLOW)
    except Exception:  # noqa: BLE001 - exporter failure must not change the receipt
        _lost(Loss.TRACE)


def record_read(logger: logging.Logger, decision: ReadDecision) -> None:
    if (
        type(decision.boundary) is not PolicyBoundary
        or type(decision.outcome) is not PolicyDecisionOutcome
        or type(decision.reason) is not ReadReason
    ):
        _lost(Loss.UNSUPPORTED)
        return
    fields = {"outcome": decision.outcome.value}
    if decision.outcome is PolicyDecisionOutcome.DENY:
        fields["error_code"] = decision.reason.value
    _log(logger, f"chat.private_read.{decision.boundary.value}", fields)


def record(signal: Signal) -> None:
    if type(signal) is Signal:
        phase, result = signal.value
    else:
        _lost(Loss.UNSUPPORTED)
        phase, result = "diagnostics", "unsupported"
    if phase == "interpretation":
        phase_signal(Axis.VERIFICATION, result)
    elif phase != "diagnostics":
        phase_signal(Axis.CONTROL, phase)
        phase_signal(Axis.AUTHORITY, result)
    name = f"chat.authority.{phase}"
    fields = {"outcome": result}
    _log(_LOG, name, fields)
    _trace(name, fields)


class Checkpoint(Enum):
    DIRECT = "p1"
    INTERPRET = "p2"
    REVISE = "p3"
    REPLAY = "receipt"
    SUPERSEDED = "superseded"
    DISPATCH = "dispatch"
    ESTIMATE = "estimate"


_BANDS = {
    "parts": (1, 2, 4, 8, 16, 32),
    "allowed_ms": (100, 1000, 5000, 15000, 30000, 60000),
    "reserved_nano_usd": (100000, 1000000, 10000000, 100000000),
    "input_tokens": (128, 512, 2048, 8192, 32768),
    "difference": (16, 64, 256, 1024, 4096, 16384),
    "duration_ms": (1, 10, 50, 100, 500, 1000, 5000, 15000, 30000, 60000),
}


def _band(value: int | None, bounds: tuple[int, ...]) -> str:
    if type(value) is not int or value < 0:
        return "unknown"
    if not value:
        return "zero"
    return next((f"le_{n}" for n in bounds if value <= n), "above")


def checkpoint(
    point: object,
    *,
    policy: str | None = None,
    parts: int | None = None,
    allowed_ms: int | None = None,
    reserved_nano: int | None = None,
    estimated: int | None = None,
    observed: int | None = None,
) -> None:
    """Finite classes only. No raw usage, plan, prompt or correlation identifiers."""
    if type(point) is not Checkpoint:
        _lost(Loss.UNSUPPORTED)
        record(Signal.REJECTED)
        return
    name = "chat.turn.checkpoint"
    fields = {"outcome": point.value}
    _log(_LOG, name, fields)
    revision = known_policy(policy) if policy is not None else "local"
    if revision == "unavailable":
        _lost(Loss.POLICY)
    attributes = {
        **fields,
        "policy": revision,
        "parts": _band(parts, _BANDS["parts"]),
        "allowed_ms": _band(allowed_ms, _BANDS["allowed_ms"]),
        "reserved_nano_usd": _band(reserved_nano, _BANDS["reserved_nano_usd"]),
    }
    if point is Checkpoint.ESTIMATE:
        delta = (
            estimated - observed
            if type(estimated) is int and estimated >= 0 and type(observed) is int and observed >= 0
            else None
        )
        attributes.update(
            estimator="utf8-envelope-v1",
            input_tokens=_band(observed, _BANDS["input_tokens"]),
            difference=_band(abs(delta) if delta is not None else None, _BANDS["difference"]),
            estimate="unknown"
            if delta is None
            else "over"
            if delta > 0
            else "under"
            if delta < 0
            else "equal",
        )
    _trace(name, attributes)


@contextmanager
def measure(stage: AIStage, telemetry: AIStageTelemetry | None = None) -> Iterator[None]:
    start = monotonic_ns()
    try:
        yield
    finally:
        if type(stage) is AIStage:
            elapsed_ns = monotonic_ns() - start
            if telemetry is not None:
                try:
                    telemetry.record(stage, elapsed_ns)
                except Exception:  # noqa: BLE001 - optional metric sink
                    _lost(Loss.METRIC)
            elapsed = (elapsed_ns + 999_999) // 1_000_000
            if stage is AIStage.ACQUIRE:
                phase_signal(Axis.ACQUIRE, elapsed)
            fields = {
                "outcome": stage.value,
                "duration_ms": _band(elapsed, _BANDS["duration_ms"]),
            }
            _log(_LOG, "chat.turn.duration", fields)
            _trace("chat.turn.duration", fields)
        else:
            _lost(Loss.UNSUPPORTED)


_AUTHORITY = frozenset(
    (f"chat.authority.{phase}", result) for phase, result in (item.value for item in Signal)
) | {("chat.authority.diagnostics", "unsupported")}
_BAND_VALUES = {
    key: frozenset({"unknown", "zero", "above", *(f"le_{n}" for n in limits)})
    for key, limits in _BANDS.items()
}


def exportable_event(name: str, attributes: Mapping[str, object]) -> bool:
    """Apply the producer catalog again to the complete event at the SDK boundary."""
    outcome = attributes.get("outcome")
    if type(outcome) is not str:
        return False
    if name == "chat.turn.duration":
        return (
            attributes.keys() == {"outcome", "duration_ms"}
            and outcome in {stage.value for stage in AIStage}
            and type(attributes["duration_ms"]) is str
            and attributes["duration_ms"] in _BAND_VALUES["duration_ms"]
        )
    if name != "chat.turn.checkpoint":
        return len(attributes) == 1 and (name, outcome) in _AUTHORITY
    policy = attributes.get("policy")
    if type(policy) is not str or policy not in ("local", known_policy(policy)):
        return False
    if outcome not in {point.value for point in Checkpoint}:
        return False
    bands = {"parts", "allowed_ms", "reserved_nano_usd"}
    fields = {"outcome", "policy"}
    if outcome == Checkpoint.ESTIMATE.value:
        bands.update(("input_tokens", "difference"))
        fields.update(("estimator", "estimate"))
        if attributes.get("estimator") != "utf8-envelope-v1" or attributes.get("estimate") not in (
            "unknown",
            "over",
            "under",
            "equal",
        ):
            return False
    return attributes.keys() == fields | bands and all(
        type(attributes[k]) is str and attributes[k] in _BAND_VALUES[k] for k in bands
    )
