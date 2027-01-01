"""Closed application inventory. The empty deployment cannot inherit model or login access."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from types import MappingProxyType
from uuid import UUID

from pydantic import ValidationError

from dante.modules.intelligence.contracts.connector import (
    Busy,
    Grant,
    Link,
    Mode,
    Profile,
    Scope,
    SegmentedBusy,
    Verb,
    Window,
)


class MissingCapabilityError(ValueError): ...


class NotPermittedError(ValueError): ...


class NeedsReconnectError(ValueError): ...


# Reference translator v1 owns remote placement only. No PUT, native writes,
# invitation, history, atomic free-slot guard, arbitrary tool or URL capability.
_SHAPES: Mapping[Verb, tuple[Mode, str, str]] = MappingProxyType(
    {
        "create": (
            "action",
            "identity slot correlation",
            "create_only stable_identity no_invitations",
        ),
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
)


def offline_profiles(
    recipient: UUID,
    purpose: UUID,
    *,
    lifetime_seconds: int,
    max_checks: int,
    max_pages: int,
    max_changes: int,
    lifecycle: bool = False,
    segmented: bool = False,
    compound_receipts: bool = False,
) -> tuple[Profile, ...]:
    """Build synthetic capabilities for explicit injection, never registered on startup."""
    return tuple(
        Profile(
            verb=verb,
            mode=mode,
            recipient=recipient,
            purpose=purpose,
            fields=frozenset(fields.split())
            | ({"delivery"} if compound_receipts is True and verb == "status" else set()),
            guarantees=frozenset(claims.split())
            | ({"split_intersections"} if segmented and verb == "busy" else set())
            | ({"compound_receipts"} if compound_receipts is True and verb == "status" else set()),
            lifetime_seconds=lifetime_seconds,
            max_checks=max_checks,
            max_pages=max_pages,
            max_changes=max_changes,
        )
        for verb, (mode, fields, claims) in _SHAPES.items()
        if lifecycle is True or verb not in {"create", "cancel"}
    )


@dataclass(frozen=True, slots=True)
class VersionWindow:
    """Independent exclusive cutoffs for one resolved offline profile, never a grant."""

    profile: Profile
    send_until: datetime | None = None
    callback_until: datetime | None = None

    def __post_init__(self) -> None:
        try:
            checked = Profile.model_validate(self.profile)
        except ValidationError:
            raise MissingCapabilityError("unqualified_profile") from None
        object.__setattr__(self, "profile", checked)
        if self.send_until is None and self.callback_until is None:
            raise ValueError("empty_retirement")
        if self.callback_until is not None and checked.verb not in {"sync", "status"}:
            raise ValueError("no_callback")
        for field_name in ("send_until", "callback_until"):
            end = getattr(self, field_name)
            if end is not None:
                if not isinstance(end, datetime) or end.utcoffset() is None:
                    raise ValueError("missing_timezone")
                object.__setattr__(self, field_name, end.astimezone(UTC))


@dataclass(frozen=True, slots=True)
class Inventory:
    profiles: tuple[Profile, ...] = ()
    retirements: tuple[VersionWindow, ...] = field(default=(), kw_only=True)
    _windows: Mapping[Profile, VersionWindow] = field(init=False, repr=False, compare=False)
    _catalog: Mapping[tuple[UUID, UUID, Verb, int], Profile] = field(
        init=False, repr=False, compare=False
    )

    def __post_init__(self) -> None:
        # A copied model may have bypassed validation. Pin a checked snapshot
        # before using its verb as an inventory key or consulting its limits.
        try:
            checked = tuple(Profile.model_validate(p) for p in self.profiles)
        except ValidationError:
            raise MissingCapabilityError("unqualified_profile") from None
        object.__setattr__(self, "profiles", checked)
        catalog = {(p.recipient, p.purpose, p.verb, p.version): p for p in checked}
        if len(catalog) != len(checked):
            raise MissingCapabilityError("ambiguous_profile")
        for p in self.profiles:
            mode, fields, claims = _SHAPES[p.verb]
            compound = p.verb == "status" and "compound_receipts" in p.guarantees
            if (
                (p.protocol, p.translator, p.version) != (1, 1, 1)
                or p.mode != mode
                or p.fields != frozenset(fields.split()) | ({"delivery"} if compound else set())
                or (compound and "operation_proof" not in p.guarantees)
                or not p.guarantees
                <= frozenset(claims.split())
                | ({"split_intersections"} if p.verb == "busy" else set())
                | ({"compound_receipts"} if compound else set())
            ):
                raise MissingCapabilityError("unqualified_profile")
        object.__setattr__(self, "_catalog", MappingProxyType(catalog))
        windows: dict[Profile, VersionWindow] = {}
        for window in self.retirements:
            p = window.profile
            if catalog.get((p.recipient, p.purpose, p.verb, p.version)) != p or p in windows:
                raise MissingCapabilityError("ambiguous_retirement")
            windows[p] = window
        object.__setattr__(self, "retirements", tuple(windows.values()))
        object.__setattr__(self, "_windows", MappingProxyType(windows))

    def check_send(self, profile: Profile, at: datetime) -> None:
        """Supplement an already resolved profile immediately before outbound work."""
        window = self._windows.get(profile)
        if (
            window is not None
            and window.send_until is not None
            and (at.utcoffset() is None or at.astimezone(UTC) >= window.send_until)
        ):
            raise MissingCapabilityError("retired_request")

    def check_callback(self, profile: Profile, at: datetime) -> None:
        window = self._windows.get(profile)
        if (
            window is not None
            and window.callback_until is not None
            and (at.utcoffset() is None or at.astimezone(UTC) >= window.callback_until)
        ):
            raise MissingCapabilityError("retired_callback")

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
        link = scope.link
        if (
            type(grant.version) is not int
            or not _valid_revisions(link)
            or (grant.scope.link is not link and not _valid_revisions(grant.scope.link))
        ):
            raise MissingCapabilityError("no_profile")
        if (grant.scope.link is not link and grant.scope.link != link) or at >= grant.expires:
            raise NeedsReconnectError("connection_unavailable")
        if (
            (scope is not grant.scope and scope != grant.scope)
            or verb not in grant.operations
            or (recipient, purpose) != (grant.recipient, grant.purpose)
        ):
            raise NotPermittedError("scope_denied")
        p = self._catalog.get((recipient, purpose, verb, grant.version))
        if p is None or (p.service, p.protocol, p.translator) != (
            link.service,
            link.protocol,
            link.translator,
        ):
            raise MissingCapabilityError("no_profile")
        if not p.fields <= grant.fields:
            raise NotPermittedError("field_denied")
        if not required <= p.guarantees:
            raise MissingCapabilityError("unsupported_guarantee")
        return p


def _valid_revisions(link: Link) -> bool:
    # model_copy can bypass PositiveInt validation. True compares equal to 1.
    return (
        type(link.generation) is int
        and link.generation > 0
        and type(link.protocol) is int
        and type(link.translator) is int
    )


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


def reconcile_segments(bundle: SegmentedBusy) -> Busy:
    """Reconcile a validated, bounded reply. Never turn partial into empty/free."""
    parent = bundle.partial
    if parent.complete:
        raise ValueError("expected_overflow")
    window = parent.scope.window
    cursor = window.start
    crossing: set[Window] = set()
    merged: set[Window] = set()
    for part in sorted(bundle.segments, key=lambda p: p.answer.scope.window.start):
        a = part.answer
        span = a.scope.window
        if (
            part.revision != bundle.revision
            or not a.complete
            or a.observed != parent.observed
            or a.scope != parent.scope.model_copy(update={"window": span})
            or span.start != cursor
            or span.end > window.end
            or set(part.incoming) != crossing
        ):
            return parent
        left: set[Window] = set()
        right: set[Window] = set()
        for busy in a.intervals:
            if (
                busy.start < window.start
                or busy.end > window.end
                or busy.end <= span.start
                or busy.start >= span.end
            ):
                return parent
            if busy.start < span.start:
                left.add(busy)
            if busy.end > span.end:
                right.add(busy)
            merged.add(busy)
        if left != crossing:
            return parent
        crossing = right
        cursor = span.end
    if cursor != window.end or not merged.issuperset(parent.intervals):
        return parent
    return Busy(
        scope=parent.scope,
        observed=parent.observed,
        intervals=tuple(sorted(merged, key=lambda w: (w.start, w.end))),
        complete=True,
    )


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
