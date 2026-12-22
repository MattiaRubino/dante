"""Local interpretation, from original bytes to independently checked source bindings."""

import pytest

from dante.modules.intelligence.application.structured_output import (
    StructuredOutputValidationError,
    validate_structured_output,
)
from dante.modules.intelligence.contracts.model_access import StructuredOutputContract


@pytest.mark.parametrize(
    "payload",
    [
        '{"nested":{"role":"no","role":"yes"}}',
        r'{"nested":{"role":"no","r\u006fle":"yes"}}',
        r'{"value":"\ud800"}',
        '{"amount":1e9999}',
        '{"amount":NaN}',
        '{"amount":Infinity}',
        "{}{}",
        "{} tail",
        "\ufeff{}",
        "[[[[",
        "```json\n{}\n```",
    ],
)
def test_decode_refuses_lossy_or_incomplete_documents(payload: str) -> None:
    with pytest.raises(StructuredOutputValidationError):
        validate_structured_output(StructuredOutputContract("shape", "{}"), payload)


@pytest.mark.parametrize("schema", ['{"const":1}', '{"enum":[1]}', '{"const":true}'])
def test_boolean_is_not_a_numeric_enum(schema: str) -> None:
    with pytest.raises(StructuredOutputValidationError):
        validate_structured_output(
            StructuredOutputContract("shape", schema), "1" if "true" in schema else "true"
        )


def test_original_json_limits_and_exact_nested_types() -> None:
    from dante.modules.intelligence.contracts.bounded_json import Bounds, decode

    limits = Bounds(40, 2, 6, 3)
    assert decode(r'{"a":["[\"}",12]}', limits) == {"a": ['["}', 12]}
    for raw in (b'"\xff"', b'{"a":1e-999}', b"1234", b"[[[]]]", b"[1,2,3,4,5,6]", b" " * 41):
        with pytest.raises(
            ValueError, match=r"syntax|range|digits|depth|nodes|oversize|invalid_document"
        ):
            decode(raw, limits)
    with pytest.raises(ValueError, match="valid JSON"):
        StructuredOutputContract("shape", '{"type":"array","type":"object"}')
    with pytest.raises(StructuredOutputValidationError):
        validate_structured_output(StructuredOutputContract("shape", '{"const":[true]}'), "[1]")
    with pytest.raises(StructuredOutputValidationError):
        validate_structured_output(StructuredOutputContract("shape", '{"$schema":"unknown"}'), "{}")
