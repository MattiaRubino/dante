"""The private effect owner can narrow authority, never derive it from a view."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid7
from zoneinfo import ZoneInfo

import pytest

from dante.modules.intelligence.application.mandate import (
    ChangeSet,
    Consequence,
    Level,
    Right,
    Scope,
    Verdict,
    decide,
)

OWNER = uuid7(), uuid7()
SCOPE = Scope(*OWNER, uuid7(), uuid7(), 1, uuid7(), Level.EXACT)
MOVE = Consequence(Right.MOVE, uuid7(), OWNER)
NOTICE = Consequence(Right.REQUEST_RECEIPT, MOVE.target, OWNER, Right.MOVE)
PLAN = ChangeSet(SCOPE, (MOVE, NOTICE))
WATCH = ChangeSet(
    replace(SCOPE, level=Level.DELEGATED), (Consequence(Right.PUBLISH_WINDOW, SCOPE.work, OWNER),)
)
AT = datetime(2027, 1, 1, tzinfo=UTC)
LATER = AT + timedelta(seconds=1)


@pytest.mark.parametrize(
    ("plan", "needed"),
    [
        (PLAN, frozenset((Right.ACCEPT, Right.MOVE, Right.REQUEST_RECEIPT))),
        (ChangeSet(SCOPE, (MOVE,)), frozenset((Right.ACCEPT, Right.MOVE))),
        (WATCH, frozenset((Right.CHECK, Right.PUBLISH_WINDOW))),
    ],
)
def test_every_required_right_is_independent(plan: ChangeSet, needed: frozenset[Right]) -> None:
    def verdict(rights: frozenset[Right], protected: bool = True) -> Verdict:
        return decide(
            approved=plan,
            current=plan,
            rights=rights,
            protected=protected,
            at=AT,
            deadlines=(LATER,),
        )

    assert verdict(needed) is Verdict.ALLOW
    assert verdict(needed, False) is Verdict.DENY
    for missing in needed:
        assert verdict(frozenset(Right) - {missing}) is Verdict.DENY


def test_rebinding_one_coordinate_of_an_authorized_consequence_invalidates_the_set() -> None:
    for scope in (
        replace(SCOPE, account=uuid7()),
        replace(SCOPE, person=uuid7()),
        replace(SCOPE, work=uuid7()),
        replace(SCOPE, clause=uuid7()),
        replace(SCOPE, revision=2),
        replace(SCOPE, actor=uuid7()),
        replace(SCOPE, level=Level.SIMULATION),
    ):
        assert (
            decide(
                approved=PLAN,
                current=replace(PLAN, scope=scope),
                rights=frozenset(Right),
                protected=True,
                at=AT,
                deadlines=(LATER,),
            )
            is Verdict.DENY
        )
    assert (
        decide(
            approved=PLAN,
            current=ChangeSet(SCOPE, (MOVE,)),
            rights=frozenset(Right),
            protected=True,
            at=AT,
            deadlines=(LATER,),
        )
        is Verdict.DENY
    )


@pytest.mark.parametrize(
    "plan",
    [
        ChangeSet(SCOPE, ()),
        ChangeSet(SCOPE, (NOTICE, MOVE)),
        ChangeSet(SCOPE, (MOVE, NOTICE, NOTICE)),
        ChangeSet(SCOPE, (MOVE, replace(NOTICE, after=None))),
        ChangeSet(SCOPE, (MOVE, replace(NOTICE, target=uuid7()))),
        ChangeSet(SCOPE, (MOVE, replace(NOTICE, recipient=(uuid7(), OWNER[1])))),
        ChangeSet(SCOPE, (replace(MOVE, action=Right.INVERSE),)),
        replace(PLAN, scope=replace(SCOPE, level=Level.DELEGATED)),
        replace(PLAN, scope=replace(SCOPE, level=Level.SIMULATION)),
        replace(WATCH, scope=replace(WATCH.scope, level=Level.INITIATIVE)),
        replace(WATCH, effects=(replace(WATCH.effects[0], target=uuid7()),)),
    ],
)
def test_unknown_or_indirect_action_cannot_authorize_itself(plan: ChangeSet) -> None:
    assert (
        decide(
            approved=plan,
            current=plan,
            rights=frozenset(Right),
            protected=True,
            at=AT,
            deadlines=(LATER,),
        )
        is Verdict.DENY
    )


def test_first_applicable_deadline_is_exclusive_even_across_a_repeated_hour() -> None:
    first = datetime(2027, 10, 31, 2, 30, tzinfo=ZoneInfo("Europe/Rome"))
    second = first.replace(fold=1)

    def verdict(at: datetime, *bounds: datetime | None) -> Verdict:
        return decide(
            approved=PLAN,
            current=PLAN,
            rights=frozenset(Right),
            protected=True,
            at=at,
            deadlines=bounds,
        )

    assert verdict(first, second) is Verdict.ALLOW
    assert verdict(second, first) is Verdict.DENY
    assert verdict(first, second, first) is Verdict.DENY
    assert verdict(first, None, second) is Verdict.DENY
    assert verdict(first, second.replace(tzinfo=None)) is Verdict.DENY
    assert verdict(first) is Verdict.DENY
