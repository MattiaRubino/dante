"""Strict decoding shared by schema, instance and legacy text boundaries."""

import json
import math
from dataclasses import dataclass
from fractions import Fraction
from typing import Never


@dataclass(frozen=True, slots=True)
class Bounds:
    size: int
    depth: int
    nodes: int
    digits: int

    def __post_init__(self) -> None:
        if any(
            type(n) is not int or n < 1 for n in (self.size, self.depth, self.nodes, self.digits)
        ):
            raise ValueError("invalid_bounds")

    def restrict(self, other: Bounds) -> Bounds:
        return Bounds(
            min(self.size, other.size),
            min(self.depth, other.depth),
            min(self.nodes, other.nodes),
            min(self.digits, other.digits),
        )


# Defensive ceilings for existing non-operational contracts. Structured
# interpretation additionally requires explicit per-composition limits.
CEILING = Bounds(1_048_576, 64, 65536, 128)


def _scan(text: str, b: Bounds) -> None:
    if len(text) > b.size or len(text.encode("utf-8")) > b.size:
        raise ValueError("bytes")
    depth = nodes = 0
    quoted = escaped = atom = False
    for ch in text:
        if quoted:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                quoted = False
            continue
        if ch in "[{":
            depth += 1
            nodes += 1
            if depth > b.depth:
                raise ValueError("depth")
        elif ch in "]}":
            depth -= 1
            if depth < 0:
                raise ValueError("syntax")
        elif ch == '"':
            quoted = True
            nodes += 1
        elif ch not in " \r\n\t,:":
            if not atom:
                nodes += 1
            atom = True
            continue
        atom = False
        if nodes > b.nodes:
            raise ValueError("nodes")
    if depth or quoted or nodes > b.nodes:
        raise ValueError("incomplete_or_oversize")


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate")
        result[key] = value
    return result


def _invalid(_: str) -> Never:
    raise ValueError("nonfinite")


def decode(raw: str | bytes, limits: Bounds = CEILING) -> object:
    return _decode(raw, limits, exact=False)


def decode_decimal(raw: bytes, limits: Bounds) -> object:
    """Fixed-point commands reject exponents and preserve decimal precision."""
    return _decode(raw, limits, exact=True)


def _decode(raw: str | bytes, limits: Bounds, *, exact: bool) -> object:
    b = CEILING.restrict(limits)
    if not isinstance(raw, (str, bytes)) or len(raw) > b.size:
        raise ValueError("invalid_document")

    def number(token: str) -> int | float | Fraction:
        if sum(c.isdigit() for c in token) > b.digits:
            raise ValueError("digits")
        if exact:
            if "e" in token.lower():
                raise ValueError("unsupported precision")
            return Fraction(token)
        if not any(c in token for c in ".eE"):
            return int(token)
        value = float(token)
        if not math.isfinite(value) or (
            value == 0 and any(c in "123456789" for c in token.lower().split("e")[0])
        ):
            raise ValueError("range")
        return value

    try:
        text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
        _scan(text, b)
        value: object = json.loads(
            text,
            object_pairs_hook=_unique,
            parse_constant=_invalid,
            parse_int=number,
            parse_float=number,
        )
        # Escaped lone surrogates can survive the initial UTF-8 check.
        pending = [value]
        while pending:
            item = pending.pop()
            if isinstance(item, str):
                item.encode("utf-8")
            elif isinstance(item, list):
                pending.extend(item)
            elif isinstance(item, dict):
                pending.extend(item.keys())
                pending.extend(item.values())
        return value
    except UnicodeError, json.JSONDecodeError, RecursionError:
        raise ValueError("syntax") from None
