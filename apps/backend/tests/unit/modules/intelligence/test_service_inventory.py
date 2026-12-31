"""Denominators and stock across replayed, superseded and missing owner pages."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from itertools import product
from uuid import uuid7

import pytest

from dante.modules.intelligence.application.service_inventory import (
    Acceptance,
    Completion,
    Destination,
    Family,
    Inventory,
    Outstanding,
    Stock,
    Terminal,
    inventory,
)

END = datetime(2027, 1, 1, tzinfo=UTC)
HOUR = timedelta(hours=1)


def _observe(terminals: list[Terminal], stock: list[Stock], *, covered: bool = True) -> Inventory:
    return inventory(
        iter(terminals),
        iter(stock),
        start=END - HOUR,
        end=END,
        as_of=END,
        age_limit=HOUR,
        complete=covered,
        heartbeat=covered,
    )


def test_overlapping_pages_do_not_merge_attempts_with_completions_or_undo_a_cancellation() -> None:
    key = uuid7()
    facts = [Terminal(key, family, Completion.COMPLETED, END - HOUR) for family in Family]
    facts.extend(
        Terminal(key, destination, Acceptance.UNCERTAIN, END - HOUR) for destination in Destination
    )
    facts.extend(
        [
            Terminal(uuid7(), Family.TURN, Completion.SUPERSEDED, END - HOUR),
            Terminal(uuid7(), Destination.MODEL, Acceptance.ACCEPTED, END - HOUR),
            Terminal(uuid7(), Family.TURN, Completion.STOPPED, END),
        ]
    )
    result = _observe(facts + facts, [])
    assert result == _observe(list(reversed(facts)), [])
    assert sum(count for _, _, count in result.completed) == len(Family) + 1
    assert (Family.TURN, Completion.SUPERSEDED, 1) in result.completed
    assert sum(count for _, _, count in result.attempts) == len(Destination) + 1
    assert (Destination.MODEL, Acceptance.UNCERTAIN, 1) in result.attempts
    assert str(key) not in repr(result)
    with pytest.raises(ValueError, match="conflicting_terminal"):
        _observe([*facts, replace(facts[-2], outcome=Acceptance.REJECTED)], [])


@pytest.mark.parametrize(("family", "kind"), tuple(product(Family, Outstanding)))
def test_stock_is_the_latest_revision_by_owner_key_and_age_not_a_replica_sum(
    family: Family, kind: Outstanding
) -> None:
    first = Stock(uuid7(), family, kind, END - 2 * HOUR, 1, END - HOUR, True)
    young = Stock(uuid7(), family, kind, END - HOUR / 2, 1, END, True)
    retired = replace(first, revision=2, observed=END, active=False)
    future = replace(young, revision=2, observed=END + HOUR, active=False)
    page = [first, young, first, future]
    before = _observe([], page)
    after = _observe([], [retired, *page, retired], covered=False)
    assert after.check_observer
    assert not after.complete
    if kind is Outstanding.PROJECTION:
        assert before.projection_lag == ((family, 2 * HOUR),)
        assert after.projection_lag == ((family, HOUR / 2),)
        assert not before.outstanding
    else:
        assert before.outstanding == ((family, kind, False, 1), (family, kind, True, 1))
        assert after.outstanding == ((family, kind, False, 1),)
        assert not before.projection_lag
    assert str(young.identity) not in repr(before)
    with pytest.raises(ValueError, match="conflicting_stock"):
        _observe([], [retired, first, replace(first, active=False)])


def test_unsettled_hold_replaces_its_reservation_at_the_inclusive_age_limit() -> None:
    reserved = Stock(uuid7(), Family.PLAN, Outstanding.RESERVED, END - HOUR, 1, END - HOUR, True)
    pending = replace(reserved, kind=Outstanding.UNSETTLED, revision=2, observed=END)
    assert _observe([], [pending, reserved, pending]).outstanding == (
        (Family.PLAN, Outstanding.UNSETTLED, True, 1),
    )
    with pytest.raises(ValueError, match="invalid_stock_time"):
        replace(pending, since=END + HOUR)
    with pytest.raises(ValueError, match="invalid_terminal"):
        Terminal(uuid7(), Family.TURN, Acceptance.ACCEPTED, END)
