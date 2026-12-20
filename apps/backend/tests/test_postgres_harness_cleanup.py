"""Regression coverage for disposable PostgreSQL Docker cleanup."""

from __future__ import annotations

import runpy
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.integration import conftest as harness

_CLEANUP = runpy.run_path(
    str(Path(__file__).resolve().parents[3] / "tooling/testing/cleanup_postgres.py")
)


def test_stale_browser_cleanup_rejects_live_recent_and_persistent_storage() -> None:
    now = datetime(2026, 12, 20, tzinfo=UTC)
    mount = {"Name": "a" * 64, "Type": "volume", "Destination": "/var/lib/postgresql"}
    cfg = {
        "Image": "dante-postgres-local:18.6",
        "Labels": {"dante.e2e.control_id": "id", "dante.e2e.smtp_control_port": "1234"},
        "Env": ["POSTGRES_DB=dante_e2e"],
    }
    state = {"Status": "exited", "FinishedAt": "2026-12-19T15:00:00Z"}
    item = {
        "Name": "/dante-fullstack-012345abcdef",
        "State": state,
        "Config": cfg,
        "Mounts": [mount],
    }
    eligible = _CLEANUP["eligible"]
    assert eligible(item, now) == mount["Name"]
    for changed in (
        {"State": {**state, "Status": "running"}},
        {"State": {**state, "FinishedAt": now.isoformat()}},
        {"Config": {**cfg, "Labels": {}}},
        {"Config": {**cfg, "Env": ["POSTGRES_DB=dante_uat"]}},
        {"Mounts": [{**mount, "Name": "dante-prod-local_prod-pg"}]},
        {"Mounts": [mount, mount]},
    ):
        assert eligible({**item, **changed}, now) is None


def test_stale_named_test_volume_requires_owner_label(monkeypatch: pytest.MonkeyPatch) -> None:
    volume = "dante-pytest-volume-012345abcdef"
    item = {
        "Name": "/dante-pytest-012345abcdef",
        "State": {"Status": "exited", "FinishedAt": "2026-12-19T15:00:00Z"},
        "Config": {"Image": "dante-postgres-local:18.6", "Env": ["POSTGRES_DB=dante"]},
        "Mounts": [{"Name": volume, "Type": "volume", "Destination": "/var/lib/postgresql"}],
    }
    eligible = _CLEANUP["eligible"]
    now = datetime(2026, 12, 20, tzinfo=UTC)
    monkeypatch.setitem(eligible.__globals__, "docker", lambda *_: '[{"Labels":null}]')
    assert eligible(item, now) is None
    monkeypatch.setitem(
        eligible.__globals__,
        "docker",
        lambda *_: '[{"Labels":{"dante.test.scope":"postgres-acceptance"}}]',
    )
    assert eligible(item, now) == volume


def test_disposable_cluster_cleanup_removes_only_its_dedicated_volume(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Every acceptance cluster teardown releases image-declared data storage."""
    calls: list[tuple[tuple[str, ...], bool]] = []

    def record(*args: str, check: bool = True) -> None:
        calls.append((args, check))

    monkeypatch.setattr(harness, "_docker", record)

    harness._remove_disposable_cluster(
        "dante-pytest-9c85a4a83d21", "dante-pytest-volume-2d6cf2b2c696"
    )

    assert calls == [
        (("rm", "--force", "--volumes", "dante-pytest-9c85a4a83d21"), False),
        (("volume", "rm", "--force", "dante-pytest-volume-2d6cf2b2c696"), False),
    ]


def test_disposable_cluster_volume_is_explicitly_labelled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Future recovery can select test data without matching LOCAL volumes."""
    calls: list[tuple[tuple[str, ...], bool]] = []

    def record(*args: str, check: bool = True) -> None:
        calls.append((args, check))

    monkeypatch.setattr(harness, "_docker", record)

    harness._create_disposable_volume("dante-pytest-volume-2d6cf2b2c696")

    assert calls == [
        (
            (
                "volume",
                "create",
                "--label",
                "dante.test.scope=postgres-acceptance",
                "dante-pytest-volume-2d6cf2b2c696",
            ),
            True,
        )
    ]


def test_disposable_cluster_retries_forwarding_error_on_new_port(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A Created test container is removed before retrying on another port."""
    calls: list[tuple[str, ...]] = []
    ports = iter((49889, 49890))

    def docker(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        del check
        calls.append(args)
        if args[0] == "run" and sum(call[0] == "run" for call in calls) == 1:
            return subprocess.CompletedProcess(
                args,
                125,
                "",
                "ports are not available: /forwards/expose returned unexpected status: 500",
            )
        return subprocess.CompletedProcess(args, 0, "created", "")

    monkeypatch.setattr(harness, "_docker", docker)
    monkeypatch.setattr(harness, "_available_loopback_port", lambda: next(ports))

    port = harness._start_disposable_postgres(
        "dante-pytest-9c85a4a83d21",
        "dante-pytest-volume-2d6cf2b2c696",
        "test-password",
    )

    assert port == 49890
    assert [call[0] for call in calls] == ["run", "rm", "run"]
    assert calls[1] == ("rm", "--force", "dante-pytest-9c85a4a83d21")
    assert "127.0.0.1:49889:5432" in calls[0]
    assert "127.0.0.1:49890:5432" in calls[2]
