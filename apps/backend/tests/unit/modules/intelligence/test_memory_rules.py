"""Rules carry actual evidence, never the projected value of another layer."""

from datetime import UTC, datetime, timedelta
from uuid import uuid7

import pytest
from pydantic import ValidationError

from dante.modules.memory.evidence import Evidence, surviving
from dante.modules.memory.rules import FieldChange, MemoryChange, expiry, resolve, segments
from dante.platform.database.mappings.chat import ActivityPreferenceRow as Rule

START = datetime(2027, 3, 22, 10, tzinfo=UTC)
DAY = timedelta(days=1)


def test_two_clocks_keep_the_basis_known_before_a_retroactive_change() -> None:
    original = Rule(
        weekly=False,
        dimension="minutes",
        generation=1,
        minutes=45,
        since_at=START,
        confirmed_at=START,
    )
    later = Rule(
        weekly=False,
        dimension="minutes",
        generation=2,
        minutes=30,
        since_at=START,
        confirmed_at=START + 2 * DAY,
    )
    rows = [later, original]
    assert resolve(rows, START, START + DAY).values == (45, None)
    assert resolve(rows, START, START + 2 * DAY).values == (30, None)
    assert resolve(rows, START - DAY, START + 2 * DAY).values == (None, None)


def test_point_week_mask_and_full_day_do_not_share_a_result() -> None:
    start = START + 6 * DAY
    end = expiry(start, "Europe/Rome")
    assert end == datetime(2027, 3, 28, 22, tzinfo=UTC)
    rows = [
        Rule(
            weekly=False,
            dimension="minutes",
            minutes=45,
            generation=1,
            since_at=START,
            confirmed_at=START,
        ),
        Rule(
            weekly=False,
            dimension="period",
            period="evening",
            generation=1,
            since_at=START,
            confirmed_at=START,
        ),
        Rule(
            weekly=True,
            dimension="period",
            period="morning",
            generation=2,
            since_at=start,
            confirmed_at=start,
            ends_at=end,
        ),
    ]
    assert resolve(rows, start, start).values == (45, "morning")
    rows.append(
        Rule(
            weekly=True,
            dimension="period",
            generation=3,
            disposition="MASK",
            since_at=start,
            confirmed_at=start,
            ends_at=end,
        )
    )
    decision = resolve(rows, start, start)
    assert decision.period
    assert decision.period.disposition == "MASK"
    assert decision.values == (45, None)
    assert resolve(rows, end, start).values == (45, "evening")
    blocks = segments(rows, start, start + DAY, start)
    assert [(a, b, x.values) for a, b, x in blocks] == [
        (start, end, (45, None)),
        (end, start + DAY, (45, "evening")),
    ]


@pytest.mark.parametrize(
    "data",
    [
        {"operation": "SET", "dimension": "minutes", "minutes": None},
        {"operation": "SET", "dimension": "period", "minutes": 30},
        {"operation": "SET", "dimension": "minutes", "minutes": False},
        {"operation": "SET", "dimension": "minutes", "minutes": 1441},
        {"operation": "MASK", "dimension": "period"},
        {"operation": "REMOVE_OVERRIDE", "dimension": "period"},
        {"operation": "RETIRE_BASE", "dimension": "minutes", "minutes": None},
        {"operation": "RESTRICT", "dimension": "period"},
    ],
)
def test_null_hard_restrictions_and_incompatible_operations_are_not_patches(
    data: dict[str, object],
) -> None:
    with pytest.raises(ValidationError):
        FieldChange.model_validate({"weekly": False, **data})


def test_ambiguous_or_unscoped_mutations_are_rejected() -> None:
    field = FieldChange(dimension="period", weekly=False, operation="SET", period="evening")
    with pytest.raises(ValidationError):
        MemoryChange(
            request=uuid7(),
            action="EDIT",
            target=uuid7(),
            expected=None,
            changes=(field, field),
            zone="UTC",
        )
    with pytest.raises(ValidationError):
        MemoryChange(request=uuid7(), action="FORGET", expected=None, zone="UTC")
    with pytest.raises(ValidationError):
        MemoryChange(
            request=uuid7(), action="FORGET_ALL", target=uuid7(), expected=None, zone="UTC"
        )


def test_only_independently_sufficient_roots_survive_a_withdrawal() -> None:
    a, b, c, d, yes = (uuid7() for _ in range(5))
    sources = [Evidence(a, a), Evidence(d, a), Evidence(yes, a), Evidence(b, b)]
    all_allowed = frozenset({a, b, c, d, yes})
    assert surviving(sources, all_allowed) == {a, b}
    assert surviving(sources, all_allowed - {a, b}) == set()
    assert surviving(sources, all_allowed - {a}) == {b}
    compatible = [Evidence(p.source, p.root, frozenset({c})) for p in sources]
    assert surviving(compatible, all_allowed - {a}) == {b}
    assert surviving(compatible, all_allowed - {a, c}) == set()


@pytest.mark.parametrize("operation", ["RETIRE_BASE", "REMOVE_OVERRIDE", "FORGET", "FORGET_ALL"])
def test_erasure_always_requires_an_explicit_confirmation(operation: str) -> None:
    single = operation in {"RETIRE_BASE", "REMOVE_OVERRIDE"}
    data: dict[str, object] = {
        "request": uuid7(),
        "expected": uuid7(),
        "target": None if operation == "FORGET_ALL" else uuid7(),
        "zone": "UTC",
        "action": "EDIT" if single else operation,
    }
    if single:
        weekly = operation == "REMOVE_OVERRIDE"
        data["changes"] = [{"dimension": "minutes", "weekly": weekly, "operation": operation}]
        if weekly:
            data["week_end"] = expiry(START, "UTC")
    with pytest.raises(ValidationError, match="confirm_exact_erasure"):
        MemoryChange.model_validate(data)
    assert MemoryChange.model_validate({**data, "confirm_erasure": True}).confirm_erasure
