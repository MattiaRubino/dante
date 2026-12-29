"""Decide over whole scoped results rather than matching a sample request."""

from datetime import UTC, datetime, timedelta
from uuid import uuid7
from zoneinfo import ZoneInfo

import pytest

from dante.modules.intelligence.application.delegation import (
    DelegationDeniedError,
    Instruction,
    Leaf,
    Limit,
    Rule,
    Target,
    Terms,
    allocate,
)
from dante.modules.intelligence.contracts.connector import Window

START = datetime(2027, 10, 1, tzinfo=UTC)
END = datetime(2027, 12, 1, tzinfo=UTC)
SCOPE = Window(start=START, end=END)
OWNER = (uuid7(), uuid7())
SIGNAL = uuid7()
ZONE = ZoneInfo("Europe/Rome")
SUBJECT = uuid7()
TARGET = Target(
    family="reserve", subject=SUBJECT, channel=uuid7(), recipient=OWNER[1], indirect=False
)
CHILD = Target(
    family="prepare", subject=uuid7(), channel=uuid7(), recipient=OWNER[1], indirect=True
)
TERMS = Terms(
    ref=uuid7(),
    revision=1,
    owner=OWNER,
    service=uuid7(),
    purpose=uuid7(),
    beneficiary=OWNER[1],
    valid=SCOPE,
    zone=ZONE.key,
    state="active",
    choose=True,
    min_direct=1,
    max_direct=1,
    max_indirect=1,
    triggers=frozenset({SIGNAL}),
    rules=tuple(
        Rule(target=t, windows=(SCOPE,), max_units=3, required=True) for t in (TARGET, CHILD)
    ),
    limits=(
        Limit(unit="seconds", cycle="day", basis="placement", per_action=5400, maximum=6400),
        Limit(unit="effects", cycle="week", basis="placement", per_action=2, maximum=2),
        Limit(unit="units", cycle="month", basis="execution", per_action=4, maximum=7),
    ),
)
FIRST = datetime(2027, 10, 31, 2, 30, tzinfo=ZONE, fold=0)
SECOND = FIRST.replace(fold=1)
LEFT = Leaf(ref=uuid7(), target=TARGET, placement=Window(start=FIRST, end=SECOND), units=3)
RIGHT = Leaf(
    ref=uuid7(),
    target=CHILD,
    placement=Window(
        start=datetime(2027, 10, 31, 23, tzinfo=UTC), end=datetime(2027, 10, 31, 23, 30, tzinfo=UTC)
    ),
    units=1,
    parent=LEFT.ref,
)
ACTION = Instruction(
    command=uuid7(),
    mandate=TERMS.ref,
    revision=1,
    service=TERMS.service,
    purpose=TERMS.purpose,
    beneficiary=OWNER[1],
    basis=uuid7(),
    deadline=END,
    selected=True,
    trigger=SIGNAL,
    leaves=(LEFT, RIGHT),
)


def test_calendar_cost_spans_repeated_hour_and_separate_civil_days_and_weeks() -> None:
    charges = allocate(TERMS, ACTION, START)
    assert [(c.period, c.amount) for c in charges] == [
        ("2027-10-31", 3600),
        ("2027-11-01", 1800),
        ("2027-10-25", 1),
        ("2027-11-01", 1),
        ("2027-10-01", 4),
    ]
    assert len({c.key(TERMS.ref) for c in charges}) == 5
    assert allocate(TERMS, ACTION.model_copy(update={"leaves": (RIGHT, LEFT)}), START) == charges
    with pytest.raises(DelegationDeniedError, match="action_limit"):
        allocate(
            TERMS,
            ACTION.model_copy(update={"leaves": (LEFT, RIGHT.model_copy(update={"units": 2}))}),
            START,
        )


@pytest.mark.parametrize("field", ["service", "purpose", "beneficiary", "mandate", "trigger"])
def test_a_trigger_does_not_transfer_an_issued_right(field: str) -> None:
    with pytest.raises(DelegationDeniedError):
        allocate(TERMS, ACTION.model_copy(update={field: uuid7()}), START)


@pytest.mark.parametrize("field", ["channel", "recipient", "subject", "family"])
def test_all_targets_must_match_their_approved_routes(field: str) -> None:
    target = CHILD.model_copy(update={field: "other" if field == "family" else uuid7()})
    with pytest.raises(DelegationDeniedError):
        allocate(
            TERMS,
            ACTION.model_copy(
                update={"leaves": (LEFT, RIGHT.model_copy(update={"target": target}))}
            ),
            START,
        )


@pytest.mark.parametrize(
    "leaves",
    [
        (),
        (LEFT,),
        (RIGHT,),
        (LEFT, LEFT, RIGHT),
        (LEFT, RIGHT, RIGHT),
        (LEFT, RIGHT.model_copy(update={"parent": uuid7()})),
        (LEFT, RIGHT.model_copy(update={"placement": None})),
        (
            LEFT,
            RIGHT.model_copy(
                update={"placement": Window(start=END, end=END + timedelta(minutes=1))}
            ),
        ),
    ],
)
def test_no_subset_extra_or_unbound_indirect_effect_is_admissible(leaves: tuple[Leaf, ...]) -> None:
    with pytest.raises(DelegationDeniedError):
        allocate(TERMS, ACTION.model_copy(update={"leaves": leaves}), START)


def test_current_request_and_initiative_are_separate_and_expire_at_first_limit() -> None:
    ordinary = TERMS.model_copy(update={"choose": False, "triggers": frozenset()})
    action = ACTION.model_copy(
        update={"trigger": None, "selected": False, "deadline": START + timedelta(seconds=1)}
    )
    assert allocate(ordinary, action, START)
    for when in (START - timedelta(seconds=1), action.deadline, END):
        with pytest.raises(DelegationDeniedError):
            allocate(ordinary, action, when)
    for wrong in (
        ACTION,
        action.model_copy(update={"selected": True}),
        action.model_copy(update={"trigger": SIGNAL}),
    ):
        with pytest.raises(DelegationDeniedError):
            allocate(ordinary, wrong, START)
    with pytest.raises(DelegationDeniedError):
        allocate(TERMS, action, START)
