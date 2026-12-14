"""Typed measurement units on the existing numeric Objective definition."""

import re
from collections.abc import Mapping
from decimal import Decimal

SESSION_MEASURE = re.compile(
    r"@dante/v1/session/(active|elapsed|paused|pauses|continuous|performed)/(0|[1-9][0-9]?|100)"
)
DURATION_UNIT = "@dante/v1/seconds"


def validate_measurement(
    unit: object, kind: object, rule: object, target: object, minimum: object, maximum: object
) -> int | None:
    if not isinstance(unit, str) or not unit.startswith("@dante/"):
        return None
    source = SESSION_MEASURE.fullmatch(unit)
    if kind not in ("quantity", "range") or (not source and unit != DURATION_UNIT):
        raise ValueError("Invalid measurement unit")
    if source and source[1] == "performed" and (kind != "quantity" or rule != "eq" or target != 1):
        raise ValueError("Session performance requires an exact target of one")
    for number in (target,) if kind == "quantity" else (minimum, maximum):
        if not isinstance(number, (int, float, Decimal)) or isinstance(number, bool):
            raise ValueError("A measurement needs a numeric threshold")
        value = Decimal(str(number))
        if (
            not value.is_finite()
            or not 0 <= value <= 9007199254740991
            or value != value.to_integral_value()
        ):
            raise ValueError("Measurements require non-negative integers")
    return int(source[2]) if source else None


def validate_template_measures(
    objectives: object, template: Mapping[str, object] | None = None
) -> None:
    if not isinstance(objectives, list):
        return
    for item in objectives:
        if not isinstance(item, dict):
            continue
        slot = validate_measurement(
            item.get("unit_code"),
            item.get("result_kind"),
            item.get("comparator_code"),
            item.get("target_value"),
            item.get("target_min"),
            item.get("target_max"),
        )
        if slot is None:
            continue
        if template is None:
            raise ValueError("Event Objectives cannot use Sessions")
        if slot == 0:
            if template.get("session_capture_mode") not in ("live", "record_and_live"):
                raise ValueError("Missing main Session")
        else:
            planned = template.get("planned_slices")
            if not isinstance(planned, list) or slot > len(planned):
                raise ValueError("Missing planned Session")
