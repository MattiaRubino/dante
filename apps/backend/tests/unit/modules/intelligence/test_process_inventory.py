"""Limits apply to all live copies of a revision, including transient processes."""

from dataclasses import replace
from itertools import product
from typing import Any

import pytest

from dante.modules.intelligence.application.capacity import Process
from dante.modules.intelligence.application.process_inventory import (
    Cluster,
    Format,
    Inference,
    Inventory,
    Manifest,
    Resources,
    Role,
    Secret,
)

WORK = Format("native-reader", 1, 2)
EACH = Resources(50, 64, 2, 4)
READER = Manifest(
    Process("reader", 1, 0, ((2, 1),)),
    Role.WORKER,
    "release",
    "build",
    EACH,
    frozenset({Secret.DATABASE}),
    frozenset({WORK}),
    0,
    3,
    5,
    800,
    900,
    "meter",
)
BASE = Inventory(1, "local", (READER,), Resources(500, 640, 20, 40), 30, 2, 3, 1, frozenset({WORK}))


def test_capacity_matches_all_engines_and_strictest_live_limit_across_rollouts() -> None:
    for replicas, extra, size, overflow, login, database, updating in product(
        (1, 3), (0, 2), (1, 5), (0, 3), (-1, 18), (-1, 16), (False, True)
    ):
        worker = replace(
            READER, process=Process("worker", replicas, extra, ((size, overflow), (1, 0)))
        )
        plan = replace(BASE, members=(worker,))
        available = (
            min(30 - 4, 28 - 4, login if login >= 0 else 28, database if database >= 0 else 28)
            - 3
            - 1
        )
        used = (replicas + (extra if updating else 0)) * (size + overflow + 1)
        cluster = Cluster(28, 4, database, login)
        if used > available:
            with pytest.raises(ValueError, match="connection_budget"):
                plan.verify(updating=updating, cluster=cluster)
        else:
            assert plan.verify(updating=updating, cluster=cluster) == available - used


def test_overlapping_releases_count_their_own_pools_and_keep_both_formats() -> None:
    previous = replace(READER, process=Process("old", 0, 2, ((5, 3),)))
    candidate = replace(
        READER,
        process=Process("new", 1, 0, ((3, 0),)),
        formats=frozenset({Format(WORK.family, 1, 1), Format(WORK.family, 2, 2)}),
    )
    plan = replace(BASE, members=(previous, candidate))
    assert plan.verify(updating=True) == 5
    with pytest.raises(ValueError, match="unserved_work_format"):
        plan.verify(updating=False)
    compatible = replace(candidate, formats=candidate.formats | {WORK})
    upgraded = replace(plan, members=(previous, compatible))
    assert upgraded.verify(updating=False) == 21
    assert upgraded.verify(updating=True) == 5
    with pytest.raises(ValueError, match="ambiguous_inventory"):
        replace(plan, members=(previous, previous))


@pytest.mark.parametrize("dimension", ["threads", "cpu_millis", "temporary_bytes", "ram_bytes"])
def test_peak_host_dimension_cannot_be_borrowed_from_spare_connections(dimension: str) -> None:
    service = replace(READER, process=replace(READER.process, extra_during_update=1))
    short = replace(BASE.resources, **{dimension: 2 * getattr(EACH, dimension) - 1})
    plan = replace(BASE, resources=short, members=(service,))
    assert plan.verify(updating=False) > 0
    with pytest.raises(ValueError, match="host_budget"):
        plan.verify(updating=True)


def test_inference_profile_has_no_backend_credential_and_needs_exact_runtime_identity() -> None:
    model = Inference(
        "device",
        "revision",
        "engine",
        "format",
        "precision",
        "template",
        "tokenizer",
        "isolated",
        4096,
    )
    server = replace(
        READER,
        role=Role.INFERENCE,
        process=Process("model", 1, 0, ()),
        secrets=frozenset(),
        inference=model,
    )
    assert server.process.peak(updating=True) == 0
    for secret in Secret:
        with pytest.raises(ValueError, match="unexpected_credential"):
            replace(server, secrets=frozenset({secret}))
    with pytest.raises(ValueError, match="invalid_inference_profile"):
        replace(server, inference=None)
    with pytest.raises(ValueError, match="invalid_inference_profile"):
        replace(model, tokenizer=" ")
    with pytest.raises(ValueError, match="unexpected_credential"):
        replace(READER, role=Role.SCHEDULER, secrets=frozenset({Secret.DATABASE, Secret.PROVIDER}))


@pytest.mark.parametrize("malformed", [True, -1, 1.5, None])
def test_counts_and_format_versions_are_exact_integers(malformed: Any) -> None:
    with pytest.raises(ValueError, match="invalid_units"):
        replace(BASE, revision=malformed)
    with pytest.raises(ValueError, match="invalid_units"):
        replace(READER, waiting=malformed)
    with pytest.raises(ValueError, match="invalid_units"):
        replace(WORK, result=malformed)
    with pytest.raises(ValueError, match="invalid_units"):
        replace(EACH, threads=malformed)
    with pytest.raises(ValueError, match="invalid_units"):
        replace(READER, process=replace(READER.process, engines=((1, malformed),)))


def test_a_ready_process_cannot_leave_live_or_transient_capacity_unaccounted() -> None:
    with pytest.raises(ValueError, match="unaccounted_engine"):
        replace(READER, process=Process("worker", 1, 0, ()))
    with pytest.raises(ValueError, match="unaccounted_engine"):
        replace(READER, secrets=frozenset())
    for engines in [((0, 0),), ((1, -1),), ((1, False),)]:
        with pytest.raises(ValueError, match=r"invalid_units|unbounded_process"):
            replace(READER, process=Process("unbounded", 1, 0, engines))
    with pytest.raises(ValueError, match="invalid_rollout"):
        BASE.verify(updating=1)  # type: ignore[arg-type]
