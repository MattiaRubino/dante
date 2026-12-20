"""Remove abandoned test DBs only. Run after the harness exits, never during a test."""

import argparse
import json
import re
import shutil
import subprocess
from datetime import UTC, datetime, timedelta
from typing import Any


def docker(*args: str) -> str:
    executable = shutil.which("docker")
    if not executable:
        raise RuntimeError("Docker CLI unavailable")
    return subprocess.check_output([executable, *args], text=True)  # noqa: S603


def eligible(info: dict[str, Any], now: datetime) -> str | None:
    """Return only the positively identified test volume. Fail closed on drift."""
    cfg = info["Config"]
    mounts = info["Mounts"]
    if (
        info["State"]["Status"] != "exited"
        or cfg["Image"] != "dante-postgres-local:18.6"
        or len(mounts) != 1
        or mounts[0]["Type"] != "volume"
        or mounts[0]["Destination"] != "/var/lib/postgresql"
        or datetime.fromisoformat(info["State"]["FinishedAt"].replace("Z", "+00:00"))
        > now - timedelta(hours=6)
    ):
        return None
    volume = str(mounts[0]["Name"])
    labels = cfg.get("Labels") or {}
    if (
        re.fullmatch(r"/dante-fullstack-[a-f0-9]{12}", info["Name"])
        and re.fullmatch("[a-f0-9]{64}", volume)
        and "POSTGRES_DB=dante_e2e" in cfg["Env"]
        and labels.get("dante.e2e.control_id")
        and labels.get("dante.e2e.smtp_control_port")
    ):
        return volume
    if (
        re.fullmatch(r"/dante-pytest-[a-f0-9]{12}", info["Name"])
        and re.fullmatch("dante-pytest-volume-[a-f0-9]{12}", volume)
        and "POSTGRES_DB=dante" in cfg["Env"]
    ):
        metadata = json.loads(docker("volume", "inspect", volume))[0]
        if (metadata.get("Labels") or {}).get("dante.test.scope") == "postgres-acceptance":
            return volume
    return None


def cleanup(*, apply: bool) -> int:
    ids = docker(
        "ps",
        "-aq",
        "--no-trunc",
        "--filter",
        "status=exited",
        "--filter",
        "name=dante-fullstack-",
        "--filter",
        "name=dante-pytest-",
    ).split()
    now = datetime.now(UTC)
    selected = {}
    for start in range(0, len(ids), 40):
        for info in json.loads(docker("inspect", *ids[start : start + 40])):
            volume = eligible(info, now)
            if volume:
                selected[info["Id"]] = volume
    print(f"Eligible exited test databases: {len(selected)}", flush=True)  # noqa: T201
    if apply and selected:
        # Never force a running container or detach a volume in use elsewhere.
        for key in selected:
            docker("rm", "--volumes", key)
            if selected[key].startswith("dante-pytest-volume-"):
                docker("volume", "rm", selected[key])
        remaining = set(docker("volume", "ls", "-q").split()).intersection(selected.values())
        if remaining:
            raise RuntimeError(f"{len(remaining)} test volumes still present")
    return len(selected)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Delete eligible disposable DBs")
    cleanup(apply=parser.parse_args().apply)
