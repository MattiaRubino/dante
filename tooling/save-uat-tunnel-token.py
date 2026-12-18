"""Store one Cloudflare connector token from a hidden WSL terminal prompt."""

import base64
import getpass
import json
import os
import sys
import warnings
from pathlib import Path
from uuid import UUID

INVALID_INPUT = (ValueError, RecursionError)
PROMPT_ERRORS = (ValueError, OSError, EOFError, KeyboardInterrupt, getpass.GetPassWarning)


def extract_token(pasted: str) -> str:
    try:
        return parse_dashboard_text(pasted)
    except INVALID_INPUT:
        raise ValueError("Invalid tunnel credential") from None


def parse_dashboard_text(pasted: str) -> str:
    # Treat even a complete dashboard command as untrusted text. Never execute it.
    token = pasted.strip().rsplit("--token ", 1)[-1].strip()
    payload = json.loads(base64.b64decode(token, validate=True))
    if not isinstance(payload, dict) or not all(
        isinstance(payload.get(key), str) and payload[key] for key in ("a", "t", "s")
    ):
        raise ValueError("Incomplete token")
    UUID(payload["t"])
    return token


def store(home: Path, token: str) -> None:
    directory = home / ".config" / "dante" / "secrets" / "uat"
    if any(p.is_symlink() for p in (directory, *directory.parents)):
        raise ValueError("Unsafe secret path")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    if directory.stat().st_uid != os.getuid() or directory.stat().st_mode & 0o077:
        raise PermissionError
    path = directory / "cloudflare-tunnel.token"
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="ascii") as output:
        output.write(token)


def main() -> int:
    if len(sys.argv) != 1 or not sys.stdin.isatty():
        sys.stderr.write("Apri un terminale WSL interattivo senza argomenti o pipe.\n")
        return 1
    os.umask(0o077)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            pasted = getpass.getpass(
                "Incolla il comando Docker di Cloudflare e premi Invio (nascosto): "
            )
        store(Path.home(), extract_token(pasted))
    except FileExistsError:
        sys.stderr.write("File già presente. Nessuna sovrascrittura.\n")
        return 1
    except PROMPT_ERRORS:
        sys.stderr.write("Salvataggio non riuscito. Controlla terminale, formato e permessi.\n")
        return 1
    sys.stdout.write("Token salvato in WSL. Tunnel ancora spento.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
