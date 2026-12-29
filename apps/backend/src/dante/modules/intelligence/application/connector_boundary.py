"""Closed application inventory. The empty deployment cannot inherit model or login access."""

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from dante.modules.intelligence.contracts.connector import (
    Busy,
    Grant,
    Mode,
    Profile,
    Scope,
    Verb,
    Window,
)


class MissingCapabilityError(ValueError): ...


class NotPermittedError(ValueError): ...


class NeedsReconnectError(ValueError): ...


# Reference translator v1 owns remote placement only. No PUT, native writes,
# invitation, history, atomic free-slot guard, arbitrary tool or URL capability.
_SHAPES: dict[Verb, tuple[Mode, str, str]] = {
    "create": ("action", "identity slot correlation", "create_only stable_identity no_invitations"),
    "cancel": ("action", "operation correlation", "single_operation receipt_only"),
    "busy": (
        "live_read",
        "busy_intervals per_calendar_status observed_at",
        "observed_busy bounded_free_if_complete",
    ),
    "sync": (
        "mirror",
        "identity revision slot origin",
        "checkpoint predecessor independent correlation",
    ),
    "status": ("live_read", "correlation result revision slot", "operation_proof"),
    "patch": (
        "action",
        "identity revision slot correlation",
        "if_match single_object no_invitations",
    ),
}


def offline_profiles(
    recipient: UUID,
    purpose: UUID,
    *,
    lifetime_seconds: int,
    max_checks: int,
    max_pages: int,
    max_changes: int,
    lifecycle: bool = False,
) -> tuple[Profile, ...]:
    """Build synthetic capabilities for explicit injection, never registered on startup."""
    return tuple(
        Profile(
            verb=verb,
            mode=mode,
            recipient=recipient,
            purpose=purpose,
            fields=frozenset(fields.split()),
            guarantees=frozenset(claims.split()),
            lifetime_seconds=lifetime_seconds,
            max_checks=max_checks,
            max_pages=max_pages,
            max_changes=max_changes,
        )
        for verb, (mode, fields, claims) in _SHAPES.items()
        if lifecycle is True or verb not in {"create", "cancel"}
    )


@dataclass(frozen=True, slots=True)
class Inventory:
    profiles: tuple[Profile, ...] = ()

    def __post_init__(self) -> None:
        if len({(p.recipient, p.purpose, p.verb, p.version) for p in self.profiles}) != len(
            self.profiles
        ):
            raise MissingCapabilityError("ambiguous_profile")
        for p in self.profiles:
            mode, fields, claims = _SHAPES[p.verb]
            if (
                (p.protocol, p.translator, p.version) != (1, 1, 1)
                or p.mode != mode
                or p.fields != frozenset(fields.split())
                or not p.guarantees <= frozenset(claims.split())
            ):
                raise MissingCapabilityError("unqualified_profile")

    def resolve(
        self,
        grant: Grant,
        scope: Scope,
        verb: Verb,
        recipient: UUID,
        purpose: UUID,
        at: datetime,
        required: frozenset[str] = frozenset(),
    ) -> Profile:
        if grant.scope.link != scope.link or at >= grant.expires:
            raise NeedsReconnectError("connection_unavailable")
        if (
            scope != grant.scope
            or verb not in grant.operations
            or (recipient, purpose) != (grant.recipient, grant.purpose)
        ):
            raise NotPermittedError("scope_denied")
        link = scope.link
        for p in self.profiles:
            if (p.verb, p.service, p.protocol, p.translator, p.recipient, p.purpose, p.version) == (
                verb,
                link.service,
                link.protocol,
                link.translator,
                recipient,
                purpose,
                grant.version,
            ):
                if not p.fields <= grant.fields:
                    raise NotPermittedError("field_denied")
                if not required <= p.guarantees:
                    raise MissingCapabilityError("unsupported_guarantee")
                return p
        raise MissingCapabilityError("no_profile")


@dataclass(frozen=True, slots=True)
class Coverage:
    busy: tuple[Window, ...]
    missing: frozenset[Scope]
    window: Window

    def free(self, slot: Window) -> bool | None:
        if slot.start < self.window.start or slot.end > self.window.end:
            return None
        if any(b.start < slot.end and slot.start < b.end for b in self.busy):
            return False
        return None if self.missing else True


def availability(
    required: frozenset[Scope],
    window: Window,
    answers: tuple[Busy, ...],
    since: datetime,
    at: datetime,
) -> Coverage:
    if since.utcoffset() is None or at.utcoffset() is None:
        raise ValueError("invalid_scope")
    since, at = since.astimezone(UTC), at.astimezone(UTC)
    window = Window.model_validate(window)
    if (
        not required
        or since > at
        or any(Scope.model_validate(scope).window != window for scope in required)
    ):
        raise ValueError("invalid_scope")
    spans: list[Window] = []
    seen: set[Scope] = set()
    complete: set[Scope] = set()
    instants: set[datetime] = set()
    for answer in answers:
        a = Busy.model_validate(answer)
        if a.scope not in required or a.scope in seen or a.scope.window != window:
            raise ValueError("wrong_calendar")
        seen.add(a.scope)
        if not since <= a.observed <= at:
            continue
        if a.complete:
            complete.add(a.scope)
            instants.add(a.observed)
        for slot in a.intervals:
            if slot.start < window.start or slot.end > window.end:
                raise ValueError("outside_window")
            spans.append(slot)
    merged: list[Window] = []
    for slot in sorted(spans, key=lambda s: s.start):
        if merged and merged[-1].end >= slot.start:
            last = merged.pop()
            slot = Window(start=last.start, end=max(last.end, slot.end))
        merged.append(slot)
    # Separate observations are not proof that the free intervals coexisted.
    return Coverage(tuple(merged), required - complete if len(instants) == 1 else required, window)
