"""Home authority signals. Only catalogued facts can cross this boundary."""

import logging
from enum import Enum

from opentelemetry import trace

from dante.modules.intelligence.home_gateway import known_policy
from dante.platform.observability.logging import log_event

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


def _project(value: object) -> tuple[str, str]:
    if not isinstance(value, Signal):
        return ("diagnostics", "unsupported")
    return value.value


def record(signal: Signal) -> None:
    phase, result = _project(signal)
    name = f"chat.authority.{phase}"
    fields = {"outcome": result}
    log_event(_LOG, logging.INFO, name, fields=fields)
    span = trace.get_current_span()
    if span.is_recording():
        span.add_event(name, fields)


class Checkpoint(Enum):
    DIRECT = "p1"
    INTERPRET = "p2"
    REVISE = "p3"
    REPLAY = "receipt"
    SUPERSEDED = "superseded"
    DISPATCH = "dispatch"
    ESTIMATE = "estimate"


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
    if not isinstance(point, Checkpoint):
        record(Signal.REJECTED)
        return
    name = "chat.turn.checkpoint"
    fields = {"outcome": point.value}
    log_event(_LOG, logging.INFO, name, fields=fields)
    span = trace.get_current_span()
    if not span.is_recording():
        return
    attributes = {
        **fields,
        "policy": known_policy(policy) if policy is not None else "local",
        "parts": _band(parts, (1, 2, 4, 8, 16, 32)),
        "allowed_ms": _band(allowed_ms, (100, 1000, 5000, 15000, 30000, 60000)),
        "reserved_nano_usd": _band(reserved_nano, (100_000, 1_000_000, 10_000_000, 100_000_000)),
    }
    if point is Checkpoint.ESTIMATE:
        delta = (
            estimated - observed
            if type(estimated) is int and estimated >= 0 and type(observed) is int and observed >= 0
            else None
        )
        attributes.update(
            estimator="utf8-envelope-v1",
            input_tokens=_band(observed, (128, 512, 2048, 8192, 32768)),
            difference=_band(
                abs(delta) if delta is not None else None, (16, 64, 256, 1024, 4096, 16384)
            ),
            estimate="unknown"
            if delta is None
            else "over"
            if delta > 0
            else "under"
            if delta < 0
            else "equal",
        )
    span.add_event(name, attributes)
