"""Closed owner-issued instructions. No natural language, credentials or inferred grants."""

from collections import Counter
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal, Self
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import (
    AfterValidator,
    AwareDatetime,
    Field,
    NonNegativeInt,
    PositiveInt,
    model_validator,
)

from dante.modules.intelligence.contracts.connector import Record, Window


def _valid_ref(value: UUID) -> UUID:
    if not value.int:
        raise ValueError("empty_reference")
    return value


type Ref = Annotated[UUID, AfterValidator(_valid_ref)]
type Cycle = Literal["mandate", "day", "week", "month"]
type Unit = Literal["effects", "seconds", "units"]


class DelegationDeniedError(ValueError):
    """No effect may be admitted from this decision."""


class Limit(Record):
    unit: Unit
    cycle: Cycle
    basis: Literal["execution", "placement"]
    per_action: PositiveInt
    maximum: PositiveInt

    @property
    def key(self) -> str:
        return f"{self.unit}/{self.cycle}/{self.basis}"


class Target(Record):
    family: Annotated[str, Field(min_length=1, pattern=r"^[a-z][a-z0-9._-]*$")]
    subject: Ref
    channel: Ref
    recipient: Ref
    indirect: bool


class Rule(Record):
    target: Target
    # Empty means a non-calendar action, never an unrestricted calendar.
    windows: tuple[Window, ...]
    max_units: PositiveInt
    required: bool


class Terms(Record):
    format: Literal[1] = 1
    ref: Ref
    revision: PositiveInt
    owner: tuple[Ref, Ref]
    beneficiary: Ref
    service: Ref
    purpose: Ref
    zone: str
    valid: Window
    state: Literal["active", "suspended", "revoked"]
    choose: bool
    min_direct: PositiveInt
    max_direct: PositiveInt
    max_indirect: NonNegativeInt
    rules: tuple[Rule, ...]
    limits: tuple[Limit, ...]
    # An empty set requires an instruction on this work, never initiative.
    triggers: frozenset[Ref]

    @model_validator(mode="after")
    def consistent(self) -> Self:
        try:
            ZoneInfo(self.zone)
        except (ValueError, ZoneInfoNotFoundError) as exc:
            raise ValueError("invalid_calendar") from exc
        if (
            self.beneficiary != self.owner[1]
            or self.min_direct > self.max_direct
            or not self.rules
            or not self.limits
            or len({r.target for r in self.rules}) != len(self.rules)
            or len({limit.key for limit in self.limits}) != len(self.limits)
            or not any(not r.target.indirect for r in self.rules)
        ):
            raise ValueError("invalid_scope")
        return self

    def successor(self, other: Terms) -> bool:
        # Never change the identity or definition of a civil counter in place.
        return (
            self.state != "revoked"
            and other.revision == self.revision + 1
            and (self.ref, self.owner, self.beneficiary, self.service, self.purpose, self.zone)
            == (other.ref, other.owner, other.beneficiary, other.service, other.purpose, other.zone)
            and {item.key for item in self.limits} == {item.key for item in other.limits}
        )


class Leaf(Record):
    ref: Ref
    target: Target
    placement: Window | None
    units: PositiveInt
    parent: Ref | None = None

    def cost(self, unit: Unit) -> int:
        if unit == "effects":
            return 1
        if unit == "units":
            return self.units
        if self.placement is None:
            raise DelegationDeniedError("duration_unknown")
        elapsed = self.placement.end - self.placement.start
        if elapsed.microseconds:
            raise DelegationDeniedError("duration_not_integral")
        return elapsed // timedelta(seconds=1)


class Instruction(Record):
    command: Ref
    mandate: Ref
    revision: PositiveInt
    service: Ref
    beneficiary: Ref
    purpose: Ref
    basis: Ref
    deadline: AwareDatetime
    selected: bool
    trigger: Ref | None
    leaves: tuple[Leaf, ...]


class Charge(Record):
    limit: str
    period: str
    amount: PositiveInt

    def key(self, grant: UUID) -> UUID:
        return uuid5(grant, f"balance/v1/{self.limit}/{self.period}")


def _period(limit: Limit, leaf: Leaf, at: datetime, zone: ZoneInfo) -> str:
    if limit.cycle == "mandate":
        return "*"
    if limit.basis == "placement":
        if leaf.placement is None:
            raise DelegationDeniedError("placement_unknown")
        at = leaf.placement.start
    date = at.astimezone(zone).date()
    if limit.cycle == "week":
        date -= timedelta(days=date.weekday())
    elif limit.cycle == "month":
        date = date.replace(day=1)
    return date.isoformat()


def allocate(terms: Terms, action: Instruction, at: datetime) -> tuple[Charge, ...]:
    """Expand all leaves of one owner-verified result before touching any balance."""
    if at.utcoffset() is None:
        raise DelegationDeniedError("clock_required")
    at = at.astimezone(UTC)
    if (
        terms.state != "active"
        or not terms.valid.start <= at < min(terms.valid.end, action.deadline)
        or (action.mandate, action.revision, action.service, action.beneficiary, action.purpose)
        != (terms.ref, terms.revision, terms.service, terms.beneficiary, terms.purpose)
        or (action.selected and not terms.choose)
        or (action.trigger not in terms.triggers if terms.triggers else action.trigger is not None)
    ):
        raise DelegationDeniedError("not_authorized")
    rules = {rule.target: rule for rule in terms.rules}
    leaves = action.leaves
    direct = {leaf.ref for leaf in leaves if not leaf.target.indirect}
    if (
        not terms.min_direct <= len(direct) <= terms.max_direct
        or len(leaves) - len(direct) > terms.max_indirect
        or len({leaf.ref for leaf in leaves}) != len(leaves)
        or not {r.target for r in terms.rules if r.required} <= {leaf.target for leaf in leaves}
    ):
        raise DelegationDeniedError("incomplete_or_expanded")
    for leaf in leaves:
        rule = rules.get(leaf.target)
        slot = leaf.placement
        if (
            not rule
            or leaf.units > rule.max_units
            or (leaf.parent not in direct if leaf.target.indirect else leaf.parent is not None)
            or (slot is None and rule.windows)
            or (
                slot is not None
                and (
                    slot.start <= at
                    or not any(w.start <= slot.start and slot.end <= w.end for w in rule.windows)
                )
            )
        ):
            raise DelegationDeniedError("outside_rule")
    zone = ZoneInfo(terms.zone)
    charges: list[Charge] = []
    for limit in terms.limits:
        totals: Counter[str] = Counter()
        for leaf in leaves:
            totals[_period(limit, leaf, at, zone)] += leaf.cost(limit.unit)
        if totals.total() > limit.per_action:
            raise DelegationDeniedError("action_limit")
        charges.extend(
            Charge(limit=limit.key, period=k, amount=v) for k, v in sorted(totals.items())
        )
    return tuple(charges)
