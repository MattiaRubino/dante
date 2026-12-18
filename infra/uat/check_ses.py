"""Validate the UAT workload identity before Docker mounts any SES files."""

import hashlib
import os
import re
import sys
from pathlib import Path

# AWS IAM Roles Anywhere 1.8.7, Linux x86-64, Amazon Linux 2023.
HELPER_SHA256 = "f11193c03ec71aec6f0f7523b734ba8d439f7c85dc09fa77011ea5e67ae33061"
UUID = r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"
CONFIG = re.compile(
    r"\[default\]\nregion = eu-west-3\n"
    r"credential_process = /run/secrets/ses-helper credential-process "
    r"--certificate /run/secrets/ses-cert --private-key /run/secrets/ses-key "
    rf"--trust-anchor-arn arn:aws:rolesanywhere:eu-west-3:([0-9]{{12}}):trust-anchor/{UUID} "
    rf"--profile-arn arn:aws:rolesanywhere:eu-west-3:\1:profile/{UUID} "
    r"--role-arn arn:aws:iam::\1:role/DanteUatSes\n?"
)


def verify(directory: Path, *, session: bool = False) -> None:
    if directory.resolve() != directory.absolute():
        raise ValueError("Unexpected SES directory symlink")
    files = (
        ("", "session-enabled", "session-config", "payload", "sender")
        if session
        else (
            "",
            "enabled",
            "config",
            "cert.pem",
            "key.pem",
            "payload",
            "sender",
            "aws_signing_helper",
        )
    )
    for name in files:
        path = directory / name
        info = path.lstat()
        mode = {"": 0o700, "aws_signing_helper": 0o500}.get(name, 0o600)
        if (
            info.st_uid != os.getuid()
            or info.st_mode & 0o7777 != mode
            or path.is_symlink()
            or (name and (not path.is_file() or not info.st_size))
        ):
            raise ValueError("Unsafe SES file or directory")
    if session:
        expected = (
            "[default]\nregion = eu-west-3\ncredential_process = /bin/cat /run/uat-mail/current\n"
        )
        if (directory / "session-config").read_text() != expected:
            raise ValueError("Unexpected session credential process")
        return
    if (directory / "enabled").read_text().strip() != "verified-free-plan":
        raise ValueError("Missing SES activation acknowledgement")
    if not CONFIG.fullmatch((directory / "config").read_text(encoding="ascii")):
        raise ValueError("Unexpected SES credential process")
    with (directory / "aws_signing_helper").open("rb") as helper:
        if hashlib.file_digest(helper, "sha256").hexdigest() != HELPER_SHA256:
            raise ValueError("Unexpected SES helper checksum")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), session=sys.argv[2:] == ["session"])
