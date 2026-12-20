"""Verify the live local Compose boundary without printing container metadata."""

import json
import os
import re
import shutil
import subprocess
import sys
from typing import Any

PROJECT = "dante-uat-tunnel"
NETWORKS = {
    "cloudflared": {"default"},
    "gateway": {"default", "backend"},
    "api": {"backend", "storage"},
    "uat-db": {"storage"},
}
KEYS = {
    "cloudflared": {"tunnel-token"},
    "gateway": set(),
    "api": {"runtime", "csrf", "otp", "pepper"},
    "uat-db": {"admin"},
}


def verify(
    service: str, container: dict[str, Any], google_id: str = "", *, ses: bool | str = False
) -> None:
    config = container["HostConfig"]
    networks = container["NetworkSettings"]["Networks"]
    expected_networks = NETWORKS[service].copy()
    chat = os.environ.get("DANTE_CHECK_CHAT") == "1"
    if service == "api":
        chat_settings = {v for v in container["Config"]["Env"] if v.startswith("DANTE_UAT_CHAT_")}
        expected_chat = set()
        if chat:
            expected_networks.add("chat-egress")
            expected_chat = {
                "DANTE_UAT_CHAT_ENABLED=1",
                "DANTE_UAT_CHAT_KEY_FILE=/run/secrets/openai-chat",
                f"DANTE_UAT_CHAT_ACCOUNTS={os.environ['DANTE_UAT_CHAT_ACCOUNTS']}",
            }
        if chat_settings != expected_chat:
            raise RuntimeError("Unexpected chat configuration")
        ids = [v for v in container["Config"]["Env"] if v.startswith("UAT_GOOGLE_CLIENT_ID=")]
        if ids != ([f"UAT_GOOGLE_CLIENT_ID={google_id}"] if google_id else []):
            raise RuntimeError("API Google client differs from Web release")
        if google_id:
            expected_networks.add("google-egress")
        flags = [v for v in container["Config"]["Env"] if v.startswith(("UAT_SES_", "AWS_"))]
        required = (
            {
                "UAT_SES_ENABLED=1",
                "AWS_CONFIG_FILE=/run/secrets/ses-config",
                "AWS_EC2_METADATA_DISABLED=true",
            }
            if ses
            else set()
        )
        if set(flags) != required:
            raise RuntimeError("Unexpected SES environment")
        if ses:
            expected_networks.add("ses-egress")
    if (
        not container["State"]["Running"]
        or container["State"].get("Health", {}).get("Status", "healthy") != "healthy"
        or config["Privileged"]
        or config["PortBindings"]
        or set(networks) != {f"{PROJECT}_{name}" for name in expected_networks}
    ):
        raise RuntimeError(f"Unexpected health, privilege or network configuration for {service}")
    expected = {f"/run/secrets/{key}": False for key in KEYS[service]}
    if service == "api" and chat:
        expected["/run/secrets/openai-chat"] = False
    if service == "api" and ses:
        keys: tuple[str, ...] = ("config", "payload", "sender")
        if ses == "session":
            expected["/run/uat-mail"] = False
        else:
            keys += ("key", "cert", "helper")
        for key in keys:
            expected[f"/run/secrets/ses-{key}"] = False
    if service == "gateway":
        expected.update({"/srv": False, "/etc/caddy/Caddyfile": False})
    if service == "uat-db":
        expected["/var/lib/postgresql"] = True
    elif (
        not config["ReadonlyRootfs"]
        or "ALL" not in (config["CapDrop"] or [])
        or "no-new-privileges:true" not in (config["SecurityOpt"] or [])
    ):
        raise RuntimeError(f"Unexpected sandbox configuration for {service}")
    if {m["Destination"]: m["RW"] for m in container["Mounts"]} != expected:
        raise RuntimeError(f"Unexpected mounts for {service}")


def inspect(kind: str, names: list[str]) -> list[dict[str, Any]]:
    docker = shutil.which("docker")
    if not docker:
        raise RuntimeError("Docker CLI unavailable")
    # Fixed Docker verb, validated IDs or project network names, no shell.
    data = subprocess.check_output([docker, kind, "inspect", "--", *names])  # noqa: S603
    result: list[dict[str, Any]] = json.loads(data)
    return result


def main(ids: list[str]) -> None:
    if len(ids) != len(NETWORKS) or not all(re.fullmatch("[0-9a-f]{64}", i) for i in ids):
        raise RuntimeError("Expected exactly four running UAT services")
    containers = inspect("container", ids)
    google_id = os.environ.get("UAT_GOOGLE_CLIENT_ID", "")
    mode = os.environ.get("DANTE_CHECK_SES")
    ses = "session" if mode == "session" else mode == "1"
    remaining = set(NETWORKS)
    for container in containers:
        service = container["Config"]["Labels"]["com.docker.compose.service"]
        remaining.remove(service)
        verify(service, container, google_id, ses=ses)
    names: set[str] = set().union(*NETWORKS.values())
    if os.environ.get("DANTE_CHECK_CHAT") == "1":
        names.add("chat-egress")
    if google_id:
        names.add("google-egress")
    if ses:
        names.add("ses-egress")
    for name in names:
        network = inspect("network", [f"{PROJECT}_{name}"])[0]
        if network["Internal"] != (name in {"backend", "storage"}):
            raise RuntimeError(f"Network {name} is not internal")
        peers = {
            c["Id"] for c in containers if f"{PROJECT}_{name}" in c["NetworkSettings"]["Networks"]
        }
        if set(network["Containers"]) != peers:
            raise RuntimeError(f"Unexpected peers on network {name}")
    sys.stdout.write("UAT runtime boundaries verified\n")


if __name__ == "__main__":
    main(sys.argv[1:])
