"""Focused public M5 Auth methods/password HTTP-contract proof."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import cast
from uuid import UUID

import pytest
from fastapi import Request, Response
from pydantic import SecretStr, ValidationError

from dante.auth.account_settings import DisplayPreferences
from dante.auth.contracts import (
    AdmittedSession,
    AuthenticationMethods,
    AuthenticationProviderMethod,
    AuthenticatorRemovalBlockedError,
    IssuedSession,
    PasskeyMethod,
    Principal,
)
from dante.auth.first_profile import ProfileUpdate
from dante.auth.m5_api import (
    PasswordEstablishRequest,
    current_profile,
    establish_password,
    get_authentication_methods,
    list_sessions,
    offer_profile,
    read_settings,
    remove_password,
    revoke_others,
    save_preferences,
    save_profile,
)
from dante.auth.provider_flow_runtime import ProviderFlowRuntime
from dante.platform.http.problem import ProblemError

_ACCOUNT_REF = UUID("00000000-0000-4000-8000-000000000001")
_SESSION_REF = UUID("00000000-0000-4000-8000-000000000002")
_EXTERNAL_IDENTITY_REF = UUID("00000000-0000-4000-8000-000000000003")
_PASSKEY_REF = UUID("00000000-0000-4000-8000-000000000004")


def _synthetic_value(label: str) -> str:
    return f"dante-test-{label}-{_ACCOUNT_REF.hex}"


_SESSION_SECRET = _synthetic_value("session")
_CSRF_TOKEN = _synthetic_value("csrf")
_NEW_PASSWORD = _synthetic_value("new-password")
_ROTATED_SESSION_SECRET = _synthetic_value("rotated-session")
_ROTATED_CSRF_TOKEN = _synthetic_value("rotated-csrf")


def _principal() -> Principal:
    now = datetime(2026, 9, 1, 10, 0, tzinfo=UTC)
    return Principal(
        account_ref=_ACCOUNT_REF,
        auth_session_ref=_SESSION_REF,
        authenticated_at=now - timedelta(days=1),
        recent_auth_at=now,
    )


def _admitted() -> AdmittedSession:
    return AdmittedSession(
        principal=_principal(),
        expires_at=datetime(2026, 10, 1, 10, 0, tzinfo=UTC),
        csrf_token=SecretStr(_CSRF_TOKEN),
    )


def _issued() -> IssuedSession:
    return IssuedSession(
        principal=_principal(),
        expires_at=datetime(2026, 10, 1, 10, 0, tzinfo=UTC),
        session_secret=SecretStr(_ROTATED_SESSION_SECRET),
        csrf_token=SecretStr(_ROTATED_CSRF_TOKEN),
    )


def _request(*, csrf: bool = False) -> Request:
    headers: list[tuple[bytes, bytes]] = [
        (b"cookie", f"__Host-dante-session={_SESSION_SECRET}".encode("ascii")),
    ]
    if csrf:
        headers.append((b"x-dante-csrf", _CSRF_TOKEN.encode("ascii")))
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/api/v1/auth/methods",
            "headers": headers,
            "state": {"request_id": "test-request-id"},
        }
    )


class _AuthService:
    def __init__(self, admitted: AdmittedSession | None = None) -> None:
        self.admitted = admitted
        self.presented: list[str | None] = []

    async def admit_session(self, cookie_value: str | None) -> AdmittedSession | None:
        self.presented.append(cookie_value)
        return self.admitted


class _AuthenticatorService:
    def __init__(self) -> None:
        self.calls = 0

    async def authentication_methods(self, *, admitted: AdmittedSession) -> AuthenticationMethods:
        assert admitted.principal.account_ref == _ACCOUNT_REF
        self.calls += 1
        return AuthenticationMethods(
            password_established=True,
            providers=(
                AuthenticationProviderMethod(
                    external_identity_ref=_EXTERNAL_IDENTITY_REF,
                    provider_code="google",
                    provider_email_address="person@example.com",
                    provider_email_private=False,
                ),
            ),
            active_passkey_count=1,
            recovery_eligible_email_count=1,
        )


class _PasskeyService:
    def __init__(self) -> None:
        self.calls = 0

    async def list_passkeys(self, *, admitted: AdmittedSession) -> tuple[PasskeyMethod, ...]:
        assert admitted.principal.account_ref == _ACCOUNT_REF
        self.calls += 1
        return (
            PasskeyMethod(
                passkey_credential_ref=_PASSKEY_REF,
                label="Work laptop",
                transports=("internal",),
                backup_eligible=True,
                backup_state=False,
                created_at=datetime(2026, 8, 30, 10, 0, tzinfo=UTC),
                last_used_at=datetime(2026, 9, 1, 9, 0, tzinfo=UTC),
            ),
        )


def _runtime(passkey_service: _PasskeyService) -> ProviderFlowRuntime:
    return cast(
        ProviderFlowRuntime,
        type("Runtime", (), {"passkey_service": passkey_service})(),
    )


class _LifecycleService:
    session_cookie_max_age_seconds = 3600

    def __init__(
        self,
        *,
        issued: IssuedSession | None = None,
        removal_error: Exception | None = None,
    ) -> None:
        self.issued = issued or _issued()
        self.removal_error = removal_error
        self.establish_calls: list[tuple[UUID, str, str]] = []
        self.remove_calls: list[tuple[UUID, str]] = []

    async def establish_password(
        self,
        *,
        admitted: AdmittedSession,
        presented_session_secret: str,
        new_password: str,
    ) -> IssuedSession:
        self.establish_calls.append(
            (
                admitted.principal.account_ref,
                presented_session_secret,
                new_password,
            )
        )
        return self.issued

    async def remove_password(
        self,
        *,
        admitted: AdmittedSession,
        presented_session_secret: str,
    ) -> IssuedSession:
        self.remove_calls.append((admitted.principal.account_ref, presented_session_secret))
        if self.removal_error is not None:
            raise self.removal_error
        return self.issued


@pytest.mark.asyncio
async def test_methods_returns_safe_account_wide_inventory() -> None:
    auth_service = _AuthService(_admitted())
    authenticator_service = _AuthenticatorService()
    passkey_service = _PasskeyService()

    result = await get_authentication_methods(
        _request(),
        Response(),
        auth_service,
        authenticator_service,
        _runtime(passkey_service),
    )

    assert auth_service.presented == [_SESSION_SECRET]
    assert authenticator_service.calls == 1
    assert passkey_service.calls == 1
    assert result.model_dump(mode="json") == {
        "password_established": True,
        "providers": [
            {
                "external_identity_ref": str(_EXTERNAL_IDENTITY_REF),
                "provider_code": "google",
                "provider_email_address": "person@example.com",
                "provider_email_private": False,
            }
        ],
        "passkeys": [
            {
                "passkey_credential_ref": str(_PASSKEY_REF),
                "label": "Work laptop",
                "transports": ["internal"],
                "backup_eligible": True,
                "backup_state": False,
                "created_at": "2026-08-30T10:00:00Z",
                "last_used_at": "2026-09-01T09:00:00Z",
            }
        ],
        "active_passkey_count": 1,
        "recovery_eligible_email_count": 1,
    }


@pytest.mark.asyncio
async def test_methods_requires_an_admitted_server_session_and_clears_stale_cookie() -> None:
    response = Response()
    passkey_service = _PasskeyService()

    with pytest.raises(ProblemError) as error:
        await get_authentication_methods(
            _request(),
            response,
            _AuthService(),
            _AuthenticatorService(),
            _runtime(passkey_service),
        )

    assert error.value.status == 401
    assert error.value.code == "auth.authentication_required"
    assert passkey_service.calls == 0
    assert "__Host-dante-session=" in response.headers["set-cookie"]
    assert "Max-Age=0" in response.headers["set-cookie"]


@pytest.mark.asyncio
async def test_password_establishment_requires_session_bound_csrf_before_mutation() -> None:
    lifecycle = _LifecycleService()

    with pytest.raises(ProblemError) as error:
        await establish_password(
            PasswordEstablishRequest(new_password=_NEW_PASSWORD),
            _request(csrf=False),
            Response(),
            _AuthService(_admitted()),
            lifecycle,
        )

    assert error.value.status == 403
    assert error.value.code == "security.csrf_failed"
    assert lifecycle.establish_calls == []


@pytest.mark.asyncio
async def test_password_establishment_rotates_cookie_and_returns_authoritative_session() -> None:
    response = Response()
    lifecycle = _LifecycleService()

    result = await establish_password(
        PasswordEstablishRequest(new_password=_NEW_PASSWORD),
        _request(csrf=True),
        response,
        _AuthService(_admitted()),
        lifecycle,
    )

    assert lifecycle.establish_calls == [(_ACCOUNT_REF, _SESSION_SECRET, _NEW_PASSWORD)]
    assert result.authenticated is True
    assert result.account_ref == _ACCOUNT_REF
    assert result.csrf_token == _ROTATED_CSRF_TOKEN
    set_cookie = response.headers["set-cookie"]
    assert f"__Host-dante-session={_ROTATED_SESSION_SECRET}" in set_cookie
    assert "HttpOnly" in set_cookie
    assert "Secure" in set_cookie
    assert "SameSite=lax" in set_cookie


@pytest.mark.asyncio
async def test_password_removal_maps_anti_lockout_to_stable_conflict() -> None:
    lifecycle = _LifecycleService(removal_error=AuthenticatorRemovalBlockedError())

    with pytest.raises(ProblemError) as error:
        await remove_password(
            _request(csrf=True),
            Response(),
            _AuthService(_admitted()),
            lifecycle,
        )

    assert error.value.status == 409
    assert error.value.code == "auth.authenticator_removal_blocked"
    assert lifecycle.remove_calls == [(_ACCOUNT_REF, _SESSION_SECRET)]


def _profile_input() -> dict[str, object]:
    return {
        "given_name": "Ada",
        "family_name": None,
        "alias": None,
        "birth_date": None,
        "sex": None,
        "nationality": None,
        "residence_country": None,
        "city": None,
        "occupation": None,
        "languages": None,
        "height_cm": None,
        "weight_kg": None,
        "revision": 0,
    }


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("given_name", "  "),
        ("given_name", "Ada\x00C"),
        ("family_name", "a" * 129),
        ("birth_date", "2025-02-29"),
        ("birth_date", "9999-12-30"),
        ("birth_date", 0),
        ("sex", "unknown"),
        ("height_cm", -1),
        ("weight_kg", 0),
        ("weight_kg", 12.345),
        ("height_cm", True),
        ("revision", -1),
        ("account_ref", "another-account"),
        ("picture_url", "https://example.org/a.png"),
    ],
)
def test_profile_rejects_malformed_or_noneditable_fields(field: str, value: object) -> None:
    with pytest.raises(ValidationError) as error:
        ProfileUpdate.model_validate({**_profile_input(), field: value})
    assert error.value.errors()[0]["loc"] == (field,)


@pytest.mark.asyncio
async def test_profile_requires_session_for_reads_and_csrf_for_both_writes() -> None:
    with pytest.raises(ProblemError) as unauthorized:
        await current_profile(_request(), Response(), _AuthService())
    assert unauthorized.value.status == 401
    service = _AuthService(_admitted())
    with pytest.raises(ProblemError) as claim:
        await offer_profile(_request(), Response(), service)
    assert claim.value.code == "security.csrf_failed"
    with pytest.raises(ProblemError) as update:
        await save_profile(
            ProfileUpdate.model_validate(_profile_input()), _request(), Response(), service
        )
    assert update.value.code == "security.csrf_failed"


@pytest.mark.asyncio
async def test_preferences_require_authenticated_owner_and_csrf() -> None:
    with pytest.raises(ProblemError) as unauthorized:
        await read_settings(_request(), Response(), _AuthService())
    assert unauthorized.value.status == 401
    with pytest.raises(ProblemError) as sessions_denied:
        await list_sessions(_request(), Response(), _AuthService())
    assert sessions_denied.value.status == 401
    with pytest.raises(ProblemError) as logout_denied:
        await revoke_others(_request(), Response(), _AuthService(_admitted()))
    assert logout_denied.value.code == "security.csrf_failed"
    payload = DisplayPreferences(
        revision=0, ui_locale="it", fixed_zone_id=None, hour_cycle="h23", date_style="long"
    )
    with pytest.raises(ProblemError) as denied:
        await save_preferences(payload, _request(), Response(), _AuthService(_admitted()))
    assert denied.value.code == "security.csrf_failed"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("account_ref", "foreign"),
        ("ui_locale", "fr"),
        ("revision", -1),
        ("hour_cycle", "no"),
        ("fixed_zone_id", "+02:00"),
        ("fixed_zone_id", "Fake/Zone"),
        ("date_style", "z"),
    ],
)
def test_preferences_refuse_unsupported_values_and_foreign_owner(field: str, value: object) -> None:
    with pytest.raises(ValidationError):
        DisplayPreferences.model_validate(
            {
                "revision": 0,
                "ui_locale": "it",
                "fixed_zone_id": None,
                "hour_cycle": "h23",
                "date_style": "long",
                field: value,
            }
        )
