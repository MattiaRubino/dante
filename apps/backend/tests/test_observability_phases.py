"""Only closed phase marginals may reach local operator counters."""

from concurrent.futures import ThreadPoolExecutor

import pytest

from dante.modules.chat.diagnostics import Signal, record
from dante.modules.intelligence.contracts.model_access import (
    ProviderAcceptanceCertainty,
    ProviderAttemptOutcome,
)
from dante.platform.observability import phases


@pytest.mark.parametrize("axis", tuple(phases.Axis))
def test_no_dimension_can_store_an_unreviewed_value(axis: phases.Axis) -> None:
    marker = "synthetic unreviewed content"
    before, lost = phases.snapshot()
    values: tuple[object, ...] = (marker, True, -1, {}, [marker])
    for value in values:
        phases.observe(axis, value)
    after, rejected = phases.snapshot()
    assert after == before
    assert rejected == lost + 5
    assert marker not in str(after)


def test_all_classifications_reach_exactly_their_own_axis() -> None:
    assert set(phases._CATALOG).isdisjoint(phases._LIMITS)
    assert set(phases._CATALOG) | set(phases._LIMITS) == set(phases.Axis)
    assert set(phases._CATALOG[phases.Axis.TERMINAL]) == {o.value for o in ProviderAttemptOutcome}
    assert set(phases._CATALOG[phases.Axis.ACCEPTANCE]) == {
        o.value for o in ProviderAcceptanceCertainty
    }
    before, rejected = phases.snapshot()
    for axis, values in phases._CATALOG.items():
        for label in values:
            phases.observe(axis, label)
    after, loss = phases.snapshot()
    assert rejected == loss
    for axis, values in phases._CATALOG.items():
        for label in values:
            assert after[axis, label] == before.get((axis, label), 0) + 1
    for signal in Signal:
        record(signal)
    assert phases.snapshot()[1] == rejected


def test_every_numeric_boundary_is_inclusive_and_missing_is_distinct_from_zero() -> None:
    for axis, limits in phases._LIMITS.items():
        assert phases._classify(axis, None) == "unknown"
        assert phases._classify(axis, 0) == "zero"
        for bound in limits:
            assert phases._classify(axis, bound) == f"le_{bound}"
            assert phases._classify(axis, bound + 1) != f"le_{bound}"
        assert phases._classify(axis, limits[-1] + 1) == "above"


def test_concurrent_producers_keep_all_counts_and_failure_is_optional(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    key = (phases.Axis.SOLVER, "invalid")
    before = phases.snapshot()[0].get(key, 0)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda _: phases.observe(*key), range(300)))
    assert phases.snapshot()[0][key] == before + 300

    def failed(*args: object) -> str:
        raise RuntimeError("unavailable")

    monkeypatch.setattr(phases, "_classify", failed)
    phases.observe(*key)
    assert phases.snapshot()[0][key] == before + 300
