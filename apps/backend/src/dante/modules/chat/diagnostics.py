"""Home authority signals. Only catalogued facts can cross this boundary."""

import logging
from enum import Enum

from opentelemetry import trace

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
