"""Process-local, bounded phase observations. Never business receipts or user metrics."""

from collections import Counter
from enum import StrEnum
from threading import Lock


class Axis(StrEnum):
    REQUEST = "interpretation.request"
    CLAUSES = "interpretation.clauses"
    VERIFICATION = "interpretation.verification"
    BEFORE = "selection.before"
    AFTER = "selection.after"
    COVERAGE = "selection.coverage"
    DECISION = "plan.decision"
    SOLVER = "plan.solver"
    COMPARISON = "plan.comparison"
    REVISION = "plan.revision"
    PROMISE = "contact.stage"
    OCCASION = "contact.occasion"
    CONTACT = "contact.result"
    CONTROL = "authority.boundary"
    AUTHORITY = "authority.result"
    CALL = "integration.call"
    ACCEPTANCE = "integration.acceptance"
    TERMINAL = "integration.terminal"
    WITHDRAWAL = "persistence.withdrawal"
    LAG = "persistence.lag"
    RESIDUAL = "persistence.pending"
    ACQUIRE = "resources.acquire_ms"
    CAPACITY = "resources.capacity"
    EXPOSURE = "resources.exposure"
    MEASUREMENT = "resources.measurement"


_QUANTITY = (1, 2, 4, 8, 16, 32, 64, 128, 256, 512)
_LIMITS = {
    Axis.CLAUSES: _QUANTITY,
    Axis.BEFORE: _QUANTITY,
    Axis.AFTER: _QUANTITY,
    Axis.RESIDUAL: _QUANTITY,
    Axis.ACQUIRE: (1, 10, 50, 100, 500, 1000, 5000, 15000, 30000, 60000),
    Axis.LAG: (1, 60, 900, 3600, 86400, 604800),
}
_CATALOG: dict[Axis, tuple[str, ...]] = {
    Axis.REQUEST: ("dialogue", "native", "mixed", "interpret", "clarify", "silent"),
    Axis.VERIFICATION: (
        "unavailable",
        "refused",
        "incomplete",
        "invalid_response",
        "stale",
        "invalid_proposal",
        "owner_rejected",
        "reconciled",
        "unresolved",
        "restricted",
        "clarify",
    ),
    Axis.COVERAGE: ("filtered", "trimmed", "insufficient", "ambiguous", "selected", "invalid"),
    Axis.DECISION: ("simulation", "preview", "review"),
    Axis.SOLVER: ("optimal", "impossible", "timeout", "invalid"),
    Axis.COMPARISON: ("compared", "not_compared", "equivalent", "conditional"),
    Axis.REVISION: ("stale", "current"),
    Axis.PROMISE: ("check", "publication"),
    Axis.OCCASION: ("observed", "gap", "expired", "revoked", "source_removed", "capacity"),
    Axis.CONTACT: ("window", "no_window", "unknown", "published", "failed", "expired", "revoked"),
    Axis.CONTROL: ("identity", "context", "publication", "admission", "receipt", "dispatch"),
    Axis.AUTHORITY: (
        "denied",
        "allowed",
        "used",
        "failed",
        "replay",
        "continuation",
        "unresolved",
        "charge_reconciled",
        "charge_replayed",
        "timeline_changed",
        "not_sent",
        "possible",
        "established",
        "bounded",
        "complete_view",
        "stopped",
        "waiting",
        "reclaimed",
    ),
    Axis.CALL: ("dialogue", "extraction", "interpretation"),
    Axis.ACCEPTANCE: ("not_accepted", "possible", "established"),
    Axis.TERMINAL: (
        "completed",
        "incomplete",
        "refused",
        "pre_acceptance_failure",
        "transient_failure",
        "permanent_failure",
        "indeterminate",
        "cancelled",
        "invalid_response",
        "unsupported_feature",
    ),
    Axis.WITHDRAWAL: ("expired", "superseded", "paused", "conflict", "clear", "unavailable"),
    Axis.CAPACITY: ("admitted", "timeout", "budget", "blocked", "expired", "saturated"),
    Axis.EXPOSURE: (
        "reserved",
        "unknown",
        "conflict",
        "rejected",
        "not_sent",
        "completed",
        "incomplete",
        "refused",
        "invalid",
    ),
    Axis.MEASUREMENT: ("known", "partial", "unknown", "conflict", "not_accepted"),
}

_lock = Lock()
_counts: Counter[tuple[Axis, str]] = Counter()
_rejected = 0


def _classify(axis: Axis, value: object) -> str | None:
    if type(axis) is not Axis:
        return None
    limits = _LIMITS.get(axis)
    if limits is None:
        return value if type(value) is str and value in _CATALOG[axis] else None
    if value is None:
        return "unknown"
    if type(value) is not int or value < 0:
        return None
    if value == 0:
        return "zero"
    return next((f"le_{n}" for n in limits if value <= n), "above")


def observe(axis: Axis, value: object) -> None:
    """One bounded marginal at a time. Never retain a tuple describing one request."""
    global _rejected
    try:
        label = _classify(axis, value)
        with _lock:
            if label is None:
                _rejected += 1
            else:
                _counts[axis, label] += 1
    except Exception:  # noqa: BLE001 - optional diagnostics cannot change an owner decision
        return


def snapshot() -> tuple[dict[tuple[Axis, str], int], int]:
    with _lock:
        return dict(_counts), _rejected
