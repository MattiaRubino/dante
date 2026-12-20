"""Entrypoint for the private PC rehearsal. No LOCAL configuration is loaded."""

import asyncio
import os
import sys
from pathlib import Path
from typing import TypedDict

import boto3  # type: ignore[import-untyped]  # SDK has no bundled type stubs.
import httpx2
import uvicorn
from alembic import command
from alembic.config import Config
from pydantic import SecretStr
from sqlalchemy import URL

from dante.bootstrap.app import create_app
from dante.platform.config.auth import AuthSettings, EmailTransport, SmtpSecurity
from dante.platform.config.auth_provider import (
    GOOGLE_JWKS_URL,
    AuthProviderSettings,
    GoogleProviderSettings,
)
from dante.platform.config.database import DatabaseSettings
from dante.platform.config.settings import Environment, Settings
from dante.platform.database.provisioning import ProvisioningSettings, provision_database

HOST = "uat-db"
DB = "dante_uat"
PEPPER_ID = "uat-password-v1"


def secret(name: str) -> SecretStr:
    value = (Path("/run/secrets") / name).read_text(encoding="ascii").strip()
    if len(value) != 43:
        raise RuntimeError(f"Invalid UAT key file: {name}")
    return SecretStr(value)


def migrate(host: str = HOST, database: str = DB) -> None:
    settings = ProvisioningSettings(
        host=host,
        name=database,
        admin_password=secret("admin"),
        migrator_password=secret("migrator"),
        runtime_password=secret("runtime"),
        observer_password=secret("observer"),
    )
    asyncio.run(provision_database(settings))
    config = Config(toml_file="pyproject.toml")
    config.attributes["database_url"] = URL.create(
        "postgresql+psycopg",
        host=host,
        database=database,
        username="dante_migrator",
        password=settings.migrator_password.get_secret_value(),
    )
    command.upgrade(config, "head")


def check_google() -> None:
    """Public keys only. Never send credentials or user information."""
    with httpx2.Client(timeout=8, trust_env=False, follow_redirects=False) as client:
        response = client.get(GOOGLE_JWKS_URL)
        response.raise_for_status()
        keys = response.json()["keys"]
    if not any(k.get("alg") == "RS256" and k.get("kid") and k.get("n") for k in keys):
        raise RuntimeError("Missing Google signing keys")


class MailSettings(TypedDict, total=False):
    email_platform_enabled: bool
    email_transport: EmailTransport
    email_from_address: str
    ses_region: str
    email_payload_current_key_id: str
    email_payload_keys: dict[str, SecretStr]


def mail_settings() -> MailSettings:
    if os.environ.get("UAT_SES_ENABLED") != "1":
        return {"email_platform_enabled": False}
    sender = Path("/run/secrets/ses-sender").read_text(encoding="ascii").strip()
    if not sender or "@" not in sender:
        raise RuntimeError("Missing SES sender")
    return {
        "email_platform_enabled": True,
        "email_transport": EmailTransport.SES,
        "email_from_address": sender,
        "ses_region": "eu-west-3",
        "email_payload_current_key_id": "uat-mail-v1",
        "email_payload_keys": {"uat-mail-v1": secret("ses-payload")},
    }


def check_ses() -> None:
    mail = mail_settings()
    session = boto3.Session(region_name=mail["ses_region"])
    credentials = session.get_credentials()
    if credentials is None or credentials.method != "custom-process":
        raise RuntimeError("SES requires the workload credential process")
    client = session.client("sesv2")
    identity = client.get_email_identity(EmailIdentity=mail["email_from_address"])
    if not identity.get("VerifiedForSendingStatus"):
        raise RuntimeError("SES sender is not verified")


def serve() -> None:
    client_id = os.environ.get("UAT_GOOGLE_CLIENT_ID") or None
    settings = Settings(
        env=Environment.UAT,
        release_sha=os.environ["UAT_REVISION"],
        build_id=os.environ["UAT_BUILD"],
        database=DatabaseSettings(
            host=HOST, name=DB, user="dante_runtime", password=secret("runtime")
        ),
        auth=AuthSettings(
            canonical_web_origin="https://uat.dantearc.com",
            provider=AuthProviderSettings(
                google=GoogleProviderSettings(enabled=client_id is not None, client_id=client_id)
            ),
            password_current_pepper_key_id=PEPPER_ID,
            password_peppers={PEPPER_ID: secret("pepper")},
            signup_otp_current_key_id="uat-otp-v1",
            signup_otp_keys={"uat-otp-v1": secret("otp")},
            csrf_key=secret("csrf"),
            smtp_host="disabled.invalid",
            smtp_from_address="no-reply@dante.invalid",
            smtp_security=SmtpSecurity.STARTTLS,
            **mail_settings(),
            kdf_max_concurrency=2,
            signin_rate_capacity=10,
            signin_rate_window_seconds=60,
        ),
    )
    uvicorn.run(
        create_app(settings),
        host="0.0.0.0",  # noqa: S104 - internal Compose networks only, no published port
        port=8000,
        access_log=False,
        proxy_headers=False,
    )


if __name__ == "__main__":
    if sys.argv[1:] == ["migrate"]:
        migrate()
    elif sys.argv[1:] == ["migrate-prod-local"]:
        migrate("prod-db", "dante_prod")
    elif sys.argv[1:] == ["check-google"]:
        check_google()
    elif sys.argv[1:] == ["check-ses"]:
        check_ses()
    elif sys.argv[1:] == ["serve"]:
        serve()
    else:
        raise SystemExit("Expected migrate, migrate-prod-local, check-google, check-ses or serve")
