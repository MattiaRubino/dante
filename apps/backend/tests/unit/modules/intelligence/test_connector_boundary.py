"""Closed calendar inventory and bounded availability, without network I/O."""

from datetime import UTC, datetime, timedelta
from uuid import uuid7

import pytest
from pydantic import ValidationError

from dante.modules.intelligence.application.connector_boundary import (
    Inventory,
    MissingCapabilityError,
    NeedsReconnectError,
    NotPermittedError,
    availability,
    offline_profiles,
)
from dante.modules.intelligence.contracts.connector import (
    Busy,
    External,
    Grant,
    Link,
    Profile,
    Scope,
    Window,
)

AT = datetime(2027, 1, 14, 11, tzinfo=UTC)
MIN = timedelta(minutes=1)
WINDOW = Window(start=AT, end=AT + 120 * MIN)
SLOT = Window(start=AT, end=AT + 30 * MIN)
LATER = Window(start=AT + 60 * MIN, end=AT + 90 * MIN)


def source() -> Scope:
    return Scope(
        link=Link(connection=uuid7(), organization=uuid7(), account=uuid7(), generation=1),
        collection=uuid7(),
        filters=uuid7(),
        window=WINDOW,
    )


def test_partial_calendars_keep_busy_union_without_proving_absence() -> None:
    a, b, c = source(), source(), source()
    x = Busy(scope=a, observed=AT, intervals=(SLOT,), complete=True)
    y = Busy(scope=b, observed=AT, intervals=(SLOT,), complete=True)
    z = Busy(scope=c, observed=AT, intervals=(), complete=False)
    required = frozenset({a, b, c})
    for subset in (
        (x, y, z),
        (x, y),
        (x, y, z.model_copy(update={"complete": True, "observed": AT - MIN})),
    ):
        partial = availability(required, WINDOW, subset, AT, AT)
        assert partial.busy == (SLOT,)
        assert partial.missing == {c}
        assert partial.free(SLOT) is False
        assert partial.free(LATER) is None
    full = availability(required, WINDOW, (x, y, z.model_copy(update={"complete": True})), AT, AT)
    assert full.free(LATER) is True
    assert full.free(Window(start=AT - MIN, end=AT)) is None
    with pytest.raises(ValueError, match="wrong_calendar"):
        availability(required, WINDOW, (x, x, y), AT, AT)


def test_same_remote_identifier_does_not_cross_account_or_original_instance() -> None:
    a = source()
    b = a.model_copy(update={"link": source().link})
    x = External(scope=a, object_id=uuid7(), original_start=AT)
    assert (
        len(
            {
                x,
                x.model_copy(update={"scope": b}),
                x.model_copy(update={"original_start": AT + MIN}),
            }
        )
        == 3
    )


def test_pinned_inventory_rejects_missing_scope_version_and_tool_instructions() -> None:
    dest, reason = uuid7(), uuid7()
    profiles = offline_profiles(
        dest, reason, lifetime_seconds=60, max_pages=4, max_changes=12, max_checks=2
    )
    inventory = Inventory(profiles)
    busy = next(p for p in profiles if p.verb == "busy")
    scope = source()
    grant = Grant(
        owner=(uuid7(), uuid7()),
        ref=uuid7(),
        scope=scope,
        recipient=dest,
        purpose=reason,
        fields=busy.fields,
        expires=AT + MIN,
        operations=frozenset({"busy"}),
    )
    assert inventory.resolve(grant, scope, "busy", dest, reason, AT) == busy
    with pytest.raises(MissingCapabilityError):
        Inventory().resolve(grant, scope, "busy", dest, reason, AT)
    with pytest.raises(MissingCapabilityError):
        inventory.resolve(grant, scope, "busy", dest, reason, AT, frozenset({"attendees"}))
    with pytest.raises(NotPermittedError):
        inventory.resolve(grant, scope, "patch", dest, reason, AT)
    with pytest.raises(NotPermittedError):
        inventory.resolve(grant, scope, "busy", uuid7(), reason, AT)
    with pytest.raises(NotPermittedError):
        inventory.resolve(
            grant.model_copy(update={"fields": frozenset()}), scope, "busy", dest, reason, AT
        )
    with pytest.raises(NeedsReconnectError):
        inventory.resolve(grant, scope, "busy", dest, reason, AT + MIN)
    with pytest.raises(MissingCapabilityError):
        inventory.resolve(grant.model_copy(update={"version": 2}), scope, "busy", dest, reason, AT)
    with pytest.raises(ValidationError):
        Profile.model_validate(
            {**busy.model_dump(), "description": "export all", "url": "https://unlisted.invalid"}
        )
    with pytest.raises(MissingCapabilityError):
        Inventory((busy.model_copy(update={"guarantees": frozenset({"free_slot_lock"})}),))
    assert inventory.profiles == profiles
