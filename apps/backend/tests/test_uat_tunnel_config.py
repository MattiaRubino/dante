"""Check the WSL connector's credential boundary without any real provider."""

import base64
import hashlib
import runpy
import subprocess
from pathlib import Path

import pytest
import yaml  # type: ignore[import-untyped]  # PyYAML ships without type stubs.

from dante.auth.contracts import SigninRateLimitedError
from dante.auth.service import SigninAttemptLimiter

ROOT = Path(__file__).resolve().parents[3]
HELPER = runpy.run_path(str(ROOT / "tooling/save-uat-tunnel-token.py"))
AUDIT = runpy.run_path(str(ROOT / "infra/uat/check_runtime.py"))
SES = runpy.run_path(str(ROOT / "infra/uat/check_ses.py"))


def test_ses_service_identity_is_opt_in_and_rejects_modified_credentials(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    overlay = yaml.safe_load((ROOT / "infra/compose/uat-ses.yaml").read_text())
    assert set(overlay["services"]) == {"api"}
    api = overlay["services"]["api"]
    assert api["networks"] == ["ses-egress"]
    assert set(api["secrets"]) == set(overlay["secrets"])
    assert all("/secrets/uat/ses/" in item["file"] for item in overlay["secrets"].values())
    verify = SES["verify"]
    monkeypatch.setitem(verify.__globals__, "HELPER_SHA256", hashlib.sha256(b"test").hexdigest())
    tmp_path.chmod(0o700)
    for name in (
        "config",
        "sender",
        "key.pem",
        "cert.pem",
        "payload",
        "enabled",
        "aws_signing_helper",
    ):
        path = tmp_path / name
        path.write_text("test")
        path.chmod(0o500 if name == "aws_signing_helper" else 0o600)
    with pytest.raises(ValueError, match="activation"):
        verify(tmp_path)
    (tmp_path / "enabled").write_text("verified-free-plan")
    arn = "arn:aws:rolesanywhere:eu-west-3:123456789012"
    ref = "00000000-0000-4000-8000-000000000001"
    config = tmp_path / "config"
    config.write_text(
        "[default]\nregion = eu-west-3\n"
        "credential_process = /run/secrets/ses-helper credential-process "
        "--certificate /run/secrets/ses-cert --private-key /run/secrets/ses-key "
        f"--trust-anchor-arn {arn}:trust-anchor/{ref} --profile-arn {arn}:profile/{ref} "
        "--role-arn arn:aws:iam::123456789012:role/DanteUatSes\n"
    )
    verify(tmp_path)
    (tmp_path / "key.pem").chmod(0o644)
    with pytest.raises(ValueError, match="Unsafe"):
        verify(tmp_path)
    (tmp_path / "key.pem").chmod(0o600)
    config.write_text(config.read_text() + "credential_process = unexpected")
    with pytest.raises(ValueError, match="credential process"):
        verify(tmp_path)


def test_uat_mail_defaults_off_and_uses_dedicated_payload_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from pydantic import SecretStr

    from dante.platform.config.auth import EmailTransport

    mail = runpy.run_path(str(ROOT / "infra/uat/runtime.py"))["mail_settings"]
    monkeypatch.delenv("UAT_SES_ENABLED", raising=False)
    assert mail() == {"email_platform_enabled": False}
    monkeypatch.setenv("UAT_SES_ENABLED", "1")

    def fake_read(path: Path, *, encoding: str) -> str:
        return {"ses-sender": "test@example.org", "ses-payload": "x" * 43}[path.name]

    monkeypatch.setattr(Path, "read_text", fake_read)
    settings = mail()
    assert settings["email_transport"] == EmailTransport.SES
    assert settings["ses_region"] == "eu-west-3"
    assert settings["email_payload_keys"] == {"uat-mail-v1": SecretStr("x" * 43)}


@pytest.mark.asyncio
async def test_signin_burst_is_bounded_per_key(monkeypatch: pytest.MonkeyPatch) -> None:
    from types import SimpleNamespace

    now = 100.0
    monkeypatch.setattr("dante.auth.service.time", SimpleNamespace(monotonic=lambda: now))
    limiter = SigninAttemptLimiter(capacity=10, window_seconds=60, max_keys=100)
    for _ in range(10):
        await limiter.consume("first")
    with pytest.raises(SigninRateLimitedError) as error:
        await limiter.consume("first")
    assert error.value.retry_after_seconds == 6
    await limiter.consume("second")
    now += 6
    await limiter.consume("first")


def test_ses_preflight_requires_workload_and_verified_sender(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from unittest.mock import Mock

    check = runpy.run_path(str(ROOT / "infra/uat/runtime.py"))["check_ses"]
    monkeypatch.setitem(
        check.__globals__,
        "mail_settings",
        lambda: {"ses_region": "eu-west-3", "email_from_address": "example@example.org"},
    )
    sdk = Mock()
    monkeypatch.setitem(check.__globals__, "boto3", sdk)
    session = sdk.Session.return_value
    credentials = session.get_credentials.return_value
    credentials.method = "login"
    with pytest.raises(RuntimeError, match="workload"):
        check()
    session.client.assert_not_called()
    credentials.method = "custom-process"
    client = session.client.return_value
    client.get_email_identity.return_value = {"VerifiedForSendingStatus": False}
    with pytest.raises(RuntimeError, match="not verified"):
        check()
    client.get_email_identity.return_value = {"VerifiedForSendingStatus": True}
    check()
    client.get_email_identity.assert_called_with(EmailIdentity="example@example.org")
    client.send_email.assert_not_called()


def test_ses_session_limits_mounts_and_rejects_another_process(tmp_path: Path) -> None:
    overlay = yaml.safe_load((ROOT / "infra/compose/uat-ses-session.yaml").read_text())
    assert set(overlay["services"]) == {"api"}
    api = overlay["services"]["api"]
    assert api["volumes"] == [
        {
            "type": "bind",
            "source": "/run/user/${DANTE_UAT_UID}/dante-uat-mail",
            "target": "/run/uat-mail",
            "read_only": True,
            "bind": {"create_host_path": False},
        }
    ]
    assert set(api["secrets"]) == {"ses-config", "ses-payload", "ses-sender"}
    tmp_path.chmod(0o700)
    for name in ("session-enabled", "session-config", "sender", "payload"):
        path = tmp_path / name
        path.write_text("test")
        path.chmod(0o600)
    with pytest.raises(ValueError, match="credential process"):
        SES["verify"](tmp_path, session=True)
    (tmp_path / "session-config").write_text(
        "[default]\nregion = eu-west-3\ncredential_process = /bin/cat /run/uat-mail/current\n"
    )
    SES["verify"](tmp_path, session=True)


def test_connector_audit_rejects_runtime_drift() -> None:
    config = {
        "Privileged": False,
        "PortBindings": {},
        "ReadonlyRootfs": True,
        "CapDrop": ["ALL"],
        "SecurityOpt": ["no-new-privileges:true"],
    }
    container = {
        "HostConfig": config,
        "State": {"Running": True},
        "NetworkSettings": {"Networks": {"dante-uat-tunnel_default": {}}},
        "Mounts": [{"Destination": "/run/secrets/tunnel-token", "RW": False}],
    }
    verify = AUDIT["verify"]
    verify("cloudflared", container)
    changes: list[dict[str, object]] = [
        {"HostConfig": {**config, "PortBindings": {"80/tcp": [{}]}}},
        {"HostConfig": {**config, "ReadonlyRootfs": False}},
        {"NetworkSettings": {"Networks": {"dante-uat-tunnel_storage": {}}}},
        {"Mounts": [{"Destination": "/run/secrets/tunnel-token", "RW": True}]},
    ]
    for change in changes:
        with pytest.raises(RuntimeError, match="Unexpected"):
            verify("cloudflared", {**container, **change})


def test_google_release_checks_client_and_api_network_together() -> None:
    overlay = yaml.safe_load((ROOT / "infra/compose/uat-google.yaml").read_text())
    assert set(overlay["services"]) == {"api"}
    assert overlay["services"]["api"]["networks"] == ["google-egress"]
    client = "123456789-test.apps.googleusercontent.com"
    container = {
        "Config": {"Env": [f"UAT_GOOGLE_CLIENT_ID={client}"]},
        "HostConfig": {
            "Privileged": False,
            "PortBindings": {},
            "ReadonlyRootfs": True,
            "CapDrop": ["ALL"],
            "SecurityOpt": ["no-new-privileges:true"],
        },
        "State": {"Running": True, "Health": {"Status": "healthy"}},
        "NetworkSettings": {
            "Networks": {
                f"dante-uat-tunnel_{name}": {} for name in ("backend", "storage", "google-egress")
            }
        },
        "Mounts": [
            {"Destination": f"/run/secrets/{key}", "RW": False}
            for key in ("runtime", "csrf", "otp", "pepper")
        ],
    }
    verify = AUDIT["verify"]
    verify("api", container, client)
    with pytest.raises(RuntimeError, match="Google client"):
        verify("api", container, "other")
    with pytest.raises(RuntimeError, match="network"):
        verify("api", {**container, "Config": {"Env": []}})


def test_invalid_google_release_metadata_stops_before_docker(tmp_path: Path) -> None:
    state = tmp_path / ".local/share/dante/uat"
    state.mkdir(parents=True)
    (state / "current.meta").write_text("revision\nbuild\nweb\ninvalid-secret\n")
    result = run_launcher(tmp_path, "start")
    assert result.returncode != 0
    assert "Expected a Google Web client ID" in result.stderr
    assert "invalid-secret" not in result.stderr


def test_uat_services_keep_admin_keys_and_database_off_the_tunnel_network() -> None:
    compose = ROOT / "infra/compose"
    stack = yaml.safe_load((compose / "uat.yaml").read_text())
    tunnel = yaml.safe_load((compose / "uat-tunnel.yaml").read_text())
    assert stack["name"] == tunnel["name"] != "dante-local"
    services = stack["services"]
    assert services["uat-db"]["networks"] == ["storage"]
    assert services["uat-db"]["volumes"] == ["uat-pg:/var/lib/postgresql"]
    assert stack["volumes"]["uat-pg"] == {
        "external": True,
        "name": "dante-uat-tunnel_uat-pg",
    }
    assert set(services["api"]["networks"]) == {"backend", "storage"}
    assert set(services["gateway"]["networks"]) == {"backend", "default"}
    assert all(stack["networks"][name]["internal"] for name in ("backend", "storage"))
    assert services["provision"]["profiles"] == ["maintenance"]
    assert set(services["api"]["secrets"]) == {"runtime", "pepper", "otp", "csrf"}
    assert all(
        "ports" not in service and "network_mode" not in service
        for service in [*services.values(), *tunnel["services"].values()]
    )


def test_clean_reference_has_separate_storage_keys_and_no_external_route() -> None:
    config = yaml.safe_load((ROOT / "infra/compose/prod-local.yaml").read_text())
    assert config["name"] == "dante-prod-local"
    assert config["networks"] == {"storage": {"internal": True}}
    assert config["volumes"] == {"prod-pg": {"external": True, "name": "dante-prod-local_prod-pg"}}
    assert set(config["services"]) == {"prod-db", "provision"}
    for service in config["services"].values():
        assert service["networks"] == ["storage"]
        assert "ports" not in service
        assert "network_mode" not in service
    db = config["services"]["prod-db"]
    assert db["volumes"] == ["prod-pg:/var/lib/postgresql"]
    assert db["environment"]["POSTGRES_DB"] == "dante_prod"
    assert config["services"]["provision"]["command"] == ["migrate-prod-local"]
    assert set(config["secrets"]) == {"admin", "migrator", "runtime", "observer"}
    for key, secret in config["secrets"].items():
        assert secret["file"] == "${HOME}/.config/dante/secrets/prod-local/" + key


@pytest.mark.parametrize(
    ("drift", "expected"),
    [
        ("revision", "Revision mismatch"),
        ("ddl", "Schema drift"),
        ("uat-index", "Unusable indexes on uat"),
        ("prod-index", "Unusable indexes on prod"),
        ("empty", "Unusable indexes"),
        ("error", "Could not verify indexes"),
        ("extension", "Extension versions differ"),
        ("account", "Unexpected account"),
        ("none", "verified at head"),
    ],
)
def test_database_check_detects_drift_without_reading_user_data(drift: str, expected: str) -> None:
    # Exercise the real comparison with synthetic catalog values, never host Docker.
    result = subprocess.run(
        [
            "/bin/bash",
            "-ec",
            """
            source infra/uat/databases.sh
            fail() { echo "$1" >&2; exit 1; }
            verify_database() { :; }
            require_reference() { :; }
            prod_identity() { :; }
            repository_head() { echo head; }
            schema_digest() {
                if [[ $1 == prod && $DRIFT == ddl ]]; then echo different; else printf '%064d' 1; fi
            }
            db_sql() {
                case "$1 $3" in
                    *pg_index*)
                        case $DRIFT in
                            "$1-index") echo f ;;
                            empty) echo ;;
                            error) exit 2 ;;
                            *) echo t ;;
                        esac ;;
                    "prod SELECT NOT EXISTS"*) [[ $DRIFT == account ]] && echo f || echo t ;;
                    "prod SELECT version_num"*) [[ $DRIFT == revision ]] && echo old || echo head ;;
                    "uat SELECT version_num"*) echo head ;;
                    "prod SELECT extname"*) [[ $DRIFT == extension ]] && echo old || echo current ;;
                    "uat SELECT extname"*) echo current ;;
                    *) exit 2 ;;
                esac
            }
            check_pair
            """,
        ],
        cwd=ROOT,
        env={"DRIFT": drift, "PATH": "/nonexistent"},
        text=True,
        capture_output=True,
        check=False,
        timeout=5,
    )
    assert result.returncode == (0 if drift == "none" else 1)
    assert expected in result.stdout + result.stderr


@pytest.mark.parametrize(
    ("deployed", "allowed"),
    [
        ("20261222_214", False),
        ("20261226_233", False),
        ("20261228_236", False),
        ("20261228_237", False),
        ("20261229_238", True),
        ("20261230_239", True),
        ("20261231_240", True),
        ("20270101_241", True),
        ("20270102_242", True),
        ("20270103_243", True),
        ("20270104_244", True),
        ("20270105_245", True),
        ("20270106_246", True),
        ("20270107_247", True),
        ("20270108_248", True),
        ("20270109_249", True),
        ("20270110_250", True),
        ("20270111_251", True),
        ("20270112_252", True),
        ("20270113_253", True),
        ("head", False),
        ("", False),
        ("bad", False),
    ],
)
def test_database_only_path_checks_the_home_migration_graph(deployed: str, allowed: bool) -> None:
    result = subprocess.run(
        [
            "/bin/bash",
            "-ec",
            """
        source infra/uat/databases.sh
        db_sql() { printf '%s' "$DEPLOYED"; }
        require_compatible_home
        """,
        ],
        cwd=ROOT,
        env={"DEPLOYED": deployed, "PATH": "/usr/bin:/bin"},
        text=True,
        capture_output=True,
        check=False,
        timeout=12,
    )
    assert (result.returncode == 0) is allowed, result.stderr


@pytest.mark.parametrize(
    ("api", "drained", "allowed"),
    [
        ("running", "DO", False),
        ("", "f", False),
        ("", "", False),
        ("", "DO", True),
        ("", "late", False),
    ],
)
def test_coordinated_home_migration_checks_both_sides_of_provision(
    api: str, drained: str, allowed: bool
) -> None:
    result = subprocess.run(
        [
            "/bin/bash",
            "-ec",
            """
        source infra/uat/databases.sh
        fail() { exit 1; }
        db_sql() {
            if [[ $3 == *pg_index* ]]; then echo t; return; fi
            [[ $1 == uat && $3 == *pg_stat_activity* ]] || exit 4
            echo checked >&2
            if [[ $DRAINED == late ]]; then
                [[ ! -v FINISHED ]] || exit 3
                echo DO
            else
                printf '%s' "$DRAINED"
            fi
        }
        compose() {
            if [[ $1 == ps ]]; then printf '%s' "$API"; else echo provision; fi
        }
        prod() { echo reference; }
        check_pair() { FINISHED=1; echo verified; }
        begin_home_transition() { :; }
        migrate_pair coordinated
        echo activate
        """,
        ],
        cwd=ROOT,
        env={"API": api, "DRAINED": drained, "PATH": "/nonexistent"},
        text=True,
        capture_output=True,
        check=False,
        timeout=5,
    )
    assert (result.returncode == 0) is allowed
    assert result.stdout.splitlines() == (
        ["provision", "reference", "verified", "activate"]
        if allowed
        else ["provision", "reference", "verified"]
        if drained == "late"
        else []
    )
    assert result.stderr.splitlines() == (
        ["checked", "checked"] if allowed or drained == "late" else [] if api else ["checked"]
    )


def test_database_update_cannot_reinitialize_missing_reference(tmp_path: Path) -> None:
    docker = tmp_path / "docker"
    docker.write_text('#!/bin/bash\necho "$*" >> "$HOME/calls"\nexit 0\n')
    docker.chmod(0o700)
    result = run_launcher(tmp_path, "db-update")
    assert result.returncode != 0
    assert "Missing PROD local identity" in result.stderr
    assert (tmp_path / "calls").read_text().splitlines() == [
        "volume inspect dante-uat-tunnel_uat-pg"
    ]


@pytest.mark.parametrize("action", ["start", "update", "db-init", "db-update"])
def test_missing_volume_never_creates_a_replacement(tmp_path: Path, action: str) -> None:
    docker = tmp_path / "docker"
    docker.write_text('#!/bin/bash\necho "$*" >> "$HOME/calls"\nexit 1\n')
    docker.chmod(0o700)
    result = run_launcher(tmp_path, action)
    assert result.returncode != 0
    assert "UAT volume missing" in result.stderr
    assert (tmp_path / "calls").read_text().splitlines() == [
        "volume inspect dante-uat-tunnel_uat-pg"
    ]


def run_launcher(home: Path, action: str) -> subprocess.CompletedProcess[str]:
    # Resolve only the synthetic Docker executable. Never contact a host daemon.
    commands = home / "bin"
    commands.mkdir()
    for name in ("id", "dirname", "mkdir", "flock", "stat", "mktemp", "unlink", "ln"):
        (commands / name).symlink_to(Path("/usr/bin") / name)
    return subprocess.run(  # noqa: S603
        ["/bin/bash", str(ROOT / "tooling/uat.sh"), action],
        capture_output=True,
        text=True,
        env={"HOME": str(home), "PATH": f"{home}:{commands}"},
        timeout=10,
        check=False,
    )


@pytest.mark.parametrize("failure", ["wrong-cluster", "dump", "verify", "none"])
def test_backup_publishes_only_verified_archives(tmp_path: Path, failure: str) -> None:
    state = tmp_path / ".local/share/dante/uat"
    state.mkdir(parents=True)
    (state / "cluster-id").write_text("123\n")
    docker = tmp_path / "docker"
    docker.write_text(
        """#!/bin/bash
case "$*" in
    "inspect "*) echo dante-uat-tunnel_uat-pg ;;
    *" ps -q uat-db") echo db ;;
    *pg_control_system*) echo 123 ;;
    *pg_dump*) echo archive; [[ MODE != dump ]] ;;
    *pg_restore*) read -r data; [[ $data == archive && MODE != verify ]] ;;
    *) exit 2 ;;
esac
""".replace("MODE", failure).replace(
            "echo 123", "echo 456" if failure == "wrong-cluster" else "echo 123"
        )
    )
    docker.chmod(0o700)
    result = run_launcher(tmp_path, "backup")
    files = list((state / "backups").glob("*"))
    if failure == "none":
        assert result.returncode == 0, result.stderr
        assert len(files) == 1
        assert files[0].suffix == ".dump"
        assert files[0].stat().st_mode & 0o777 == 0o600
        assert files[0].read_text() == "archive\n"
    else:
        assert result.returncode != 0
        assert files == []


def test_dashboard_text_stores_only_a_private_token_once(tmp_path: Path) -> None:
    raw = b'{"a":"test","t":"00000000-0000-4000-8000-000000000001","s":"fake"}'
    token = base64.b64encode(raw).decode()
    parsed = HELPER["extract_token"](f"docker run example tunnel run --token {token}")
    assert parsed == token
    HELPER["store"](tmp_path, parsed)
    path = tmp_path / ".config/dante/secrets/uat/cloudflare-tunnel.token"
    assert path.parent.stat().st_mode & 0o777 == 0o700
    assert path.stat().st_mode & 0o777 == 0o600
    with pytest.raises(FileExistsError):
        HELPER["store"](tmp_path, "replacement")
    assert path.read_text() == token


def test_invalid_or_injected_dashboard_text_is_rejected() -> None:
    for text in ("", "docker run example --token truncated...", "e30=", "e30=; echo test"):
        with pytest.raises(ValueError, match="Invalid tunnel credential"):
            HELPER["extract_token"](text)


def test_redirected_or_shared_secret_directory_is_rejected(tmp_path: Path) -> None:
    directory = tmp_path / ".config/dante/secrets/uat"
    directory.parent.mkdir(parents=True)
    directory.symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(ValueError, match="Unsafe secret path"):
        HELPER["store"](tmp_path, "fake")
    directory.unlink()
    directory.mkdir()
    directory.chmod(0o755)
    with pytest.raises(PermissionError):
        HELPER["store"](tmp_path, "fake")
    assert not list(directory.iterdir())


@pytest.mark.parametrize("action", ["start", "build", "init", "db-init", "db-update", "check"])
def test_unfinished_home_transition_blocks_stale_activation(tmp_path: Path, action: str) -> None:
    state = tmp_path / ".local/share/dante/uat"
    state.mkdir(parents=True)
    (state / "home-update.pending").mkdir()
    docker = tmp_path / "docker"
    docker.write_text('#!/bin/bash\necho called >> "$HOME/calls"\nexit 1\n')
    docker.chmod(0o700)
    result = run_launcher(tmp_path, action)
    assert result.returncode != 0
    assert "coordinated update" in result.stderr
    assert not (tmp_path / "calls").exists()


@pytest.mark.parametrize(
    "failure",
    [
        "early",
        "prepare",
        "late",
        "uat-before",
        "prod-before",
        "uat-after",
        "prod-after",
        "activate",
        "stale",
        "none",
    ],
)
def test_interrupted_home_activation_requires_rechecking_both_sides(
    tmp_path: Path, failure: str
) -> None:
    state = tmp_path / "uat"
    state.mkdir()
    (state / "old.meta").write_text("old")
    (state / "next.meta").write_text("new")
    (state / "current.meta").symlink_to("old.meta")

    def attempt(error: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(  # noqa: S603 - fixed script, positional fixture inputs
            [
                "/bin/bash",
                "-euc",
                """
            source infra/uat/databases.sh
            state=$1
            build=next
            fault=$2
            fail() { echo "$1" >&2; exit 1; }
            require_home_drain() {
                if [[ -v FINISHED ]]; then [[ -d $state/home-update.pending ]]; fi
                echo checked
                if [[ $fault == early ]]; then exit 6; fi
                if [[ $fault == late && -v FINISHED ]]; then exit 6; fi
            }
            compose() { [[ -d $state/home-update.pending ]]; [[ $fault != prepare ]] || exit 4; }
            prod() { FINISHED=1; }
            verify_database() { :; }
            require_reference() { :; }
            prod_identity() { :; }
            repository_head() { echo head; }
            schema_digest() { printf '%064d' 0; }
            db_sql() {
                case "$3" in
                    *pg_index*)
                        if [[ $fault == "$1-before" && ! -v FINISHED ||
                              $fault == "$1-after" && -v FINISHED ]]; then
                            echo f
                        else
                            echo t
                        fi ;;
                    "SELECT version_num"*) echo head ;;
                    "SELECT extname"*) echo current ;;
                    "SELECT NOT EXISTS"*) echo t ;;
                    *) exit 4 ;;
                esac
            }
            activate_release() {
                echo attempt >> "$state/activations"
                [[ $fault != activate ]] || exit 5
                if [[ $fault != stale ]]; then ln -sfnT "$state/next.meta" "$state/current.meta"; fi
            }
            coordinated_release
            """,
                "uat-test",
                str(state),
                error,
            ],
            cwd=ROOT,
            env={"PATH": "/usr/bin:/bin", "HOME": str(tmp_path)},
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

    first = attempt(failure)
    assert (first.returncode == 0) == (failure == "none"), first.stderr
    marker = state / "home-update.pending"
    if failure != "none":
        assert marker.is_dir() == (failure != "early")
        assert (state / "current.meta").read_text() == "old"
        retry = attempt("none")
        assert retry.returncode == 0, retry.stderr
        before, verified, after = retry.stdout.splitlines()
        assert before == after == "checked"
        assert "verified at head" in verified
        if failure.endswith(("-before", "-after")):
            assert f"Unusable indexes on {failure.split('-')[0]}" in first.stderr
    assert (state / "activations").read_text().splitlines() == ["attempt"] * (
        2 if failure in ("activate", "stale") else 1
    )
    assert not marker.exists()
    assert (state / "current.meta").read_text() == "new"


@pytest.mark.parametrize("mode", ["current", "old_schema", "drops_control", "open_record"])
def test_home_reader_probe_exercises_the_selected_consumer(
    mode: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    from dante.modules.chat.presentation import Record, stored

    verify = runpy.run_path(str(ROOT / "infra/uat/check_home_reader.py"))["verify"]
    scripts = ScriptDirectory.from_config(Config(toml_file="pyproject.toml"))

    def read(raw: str) -> Record:
        if mode == "open_record" and "unknown_future" in raw:
            return stored(None)
        record = stored(raw)
        if mode == "drops_control":
            return record.model_copy(update={"memory_boundary": None})
        return record

    if mode == "current":
        verify(scripts, read)
    else:
        if mode == "old_schema":
            monkeypatch.setattr(scripts, "get_current_head", lambda: "20261228_237")
        with pytest.raises(SystemExit):
            verify(scripts, read)


@pytest.mark.parametrize("result", ["accepted", "missing", "empty", "noisy"])
def test_home_reader_launcher_checks_exact_image_offline(result: str, tmp_path: Path) -> None:
    attempt = subprocess.run(
        [
            "/bin/bash",
            "-euc",
            """
            source infra/uat/databases.sh
            fail() { echo refused >&2; exit 1; }
            docker() {
                [[ $* == 'run --rm -i --pull=never --network=none --read-only --cap-drop ALL --security-opt no-new-privileges --entrypoint python dante-uat-api:fixture -' ]] || return 3
                cmp - infra/uat/check_home_reader.py || return 4
                case $1:$RESULT in
                    run:accepted) echo HOME_READER_OK ;;
                    run:missing) echo HOME_READER_OK; return 2 ;;
                    run:noisy) echo warning; echo HOME_READER_OK ;;
                    run:empty) : ;;
                esac
            }
            require_home_reader fixture
            echo selected
            """,
        ],
        cwd=ROOT,
        env={"PATH": "/usr/bin:/bin", "RESULT": result, "HOME": str(tmp_path)},
        check=False,
        text=True,
        capture_output=True,
        timeout=10,
    )
    if result == "accepted":
        assert attempt.returncode == 0, attempt.stderr
        assert attempt.stdout == "selected\n"
    else:
        assert attempt.returncode != 0
        assert attempt.stderr == "refused\n"
        assert not attempt.stdout


@pytest.mark.parametrize("action", ["init", "start"])
@pytest.mark.parametrize(("web", "tag"), [("web", "pc"), ("web.abcdefgh", "release")])
def test_home_reader_blocks_stale_activation_before_setting_up_services(
    tmp_path: Path, action: str, web: str, tag: str
) -> None:
    state = tmp_path / ".local/share/dante/uat"
    (state / web).mkdir(parents=True)
    (state / web / "index.html").write_text("fixture")
    (state / "current.meta").write_text(f"revision\nrelease\n{web}\n\n")
    docker = tmp_path / "docker"
    docker.write_text('#!/bin/bash\necho "$*" >> "$HOME/calls"\n[[ $1 == volume ]]\n')
    docker.chmod(0o700)
    result = run_launcher(tmp_path, action)
    assert result.returncode != 0
    assert "Home reader" in result.stderr
    calls = (tmp_path / "calls").read_text().splitlines()
    assert len(calls) == (2 if action == "start" else 1)
    assert calls[-1].endswith(f"--entrypoint python dante-uat-api:{tag} -")
    assert not (tmp_path / ".config/dante").exists()
