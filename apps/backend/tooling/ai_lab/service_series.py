"""C23 offline qualification only. One isolated meter per synthetic closed cut."""

from collections.abc import Callable
from datetime import timedelta
from enum import StrEnum

from opentelemetry.metrics import CallbackOptions, Meter, Observation

from dante.modules.intelligence.application.service_inventory import (
    Acceptance,
    Completion,
    Destination,
    Family,
    Inventory,
    Outstanding,
)
from dante.modules.intelligence.application.service_report import (
    Cohorts,
    Exclusion,
    Qualification,
    Stage,
)


def _code[T: StrEnum](value: T, kind: type[T]) -> str:
    if type(value) is not kind:
        raise ValueError("invalid_dimension")
    return value.value


def _snapshot(values: list[Observation]) -> Callable[[CallbackOptions], tuple[Observation, ...]]:
    frozen = tuple(values)
    return lambda _: frozen


def qualify(meter: Meter, stock: Inventory, stages: tuple[Cohorts, ...]) -> None:
    """Preflight every point before registering anything. Polling never adds to a total."""
    if (
        stock.complete is not True
        or stock.check_observer is not False
        or not stock.start < stock.end <= stock.as_of
        or stock.age_limit <= timedelta()
    ):
        raise ValueError("unqualified_inventory")

    points: dict[str, list[Observation]] = {}
    seen: set[tuple[str, tuple[tuple[str, str], ...]]] = set()

    def add(name: str, count: int | float, **labels: str) -> None:
        key = name, tuple(sorted(labels.items()))
        expected = float if name == "projection.lag" else int
        if key in seen or type(count) is not expected or not 0 <= count < 2**63:
            raise ValueError("invalid_point")
        seen.add(key)
        points.setdefault(name, []).append(Observation(count, labels))

    for family, result, count in stock.completed:
        add(
            "work.completed", count, family=_code(family, Family), outcome=_code(result, Completion)
        )
    for destination, receipt, count in stock.attempts:
        add(
            "dispatch.attempts",
            count,
            destination=_code(destination, Destination),
            acceptance=_code(receipt, Acceptance),
        )
    for family, kind, aged, count in stock.outstanding:
        category = _code(family, Family)
        if type(aged) is not bool or kind is Outstanding.PROJECTION:
            raise ValueError("invalid_stock")
        age = "older" if aged else "recent"
        if kind is Outstanding.EFFECT:
            add("effect.unresolved", count, family=category, age=age)
        else:
            add("resources.held", count, family=category, state=_code(kind, Outstanding), age=age)
    for family, lag in stock.projection_lag:
        if type(lag) is not timedelta:
            raise ValueError("invalid_lag")
        add("projection.lag", lag.total_seconds(), family=_code(family, Family))
    for cohort in stages:
        first = cohort.initial
        if (
            first is None
            or first.check_telemetry is not False
            or type(first.status) is not Qualification
            or first.status is Qualification.INCOMPLETE
            or (first.start, first.end, first.as_of) != (stock.start, stock.end, stock.as_of)
            or first.stage is not cohort.revised.stage
            or first.due != first.timely + first.late + first.missed + first.unknown
        ):
            raise ValueError("unqualified_history")
        stage = _code(first.stage, Stage)
        for outcome, number in (
            ("timely", first.timely),
            ("late", first.late),
            ("missed", first.missed),
            ("unknown", first.unknown),
        ):
            add("promise.due", number, stage=stage, outcome=outcome)
        for reason, number in first.excluded:
            add("promise.due", number, stage=stage, outcome=_code(reason, Exclusion))

    for name, entries in points.items():
        callbacks = [_snapshot(entries)]
        if name in {"work.completed", "dispatch.attempts", "promise.due"}:
            meter.create_observable_counter("dante.ai." + name, callbacks, unit="1")
        else:
            meter.create_observable_gauge(
                "dante.ai." + name, callbacks, unit="s" if name == "projection.lag" else "1"
            )
