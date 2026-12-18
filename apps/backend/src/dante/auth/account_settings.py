"""Account-owned display policy and small identity summary for the shell."""

from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.auth.contracts import Principal
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Context,
)
from dante.platform.database.mappings.auth import (
    AccountProfileRow,
    AccountRow,
    AuthSessionRow,
    EmailIdentityRow,
)
from dante.platform.database.references import new_native_ref
from dante.platform.time import validate_iana_timezone


class DisplayPreferences(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: int = Field(strict=True, ge=0, lt=2147483647)
    ui_locale: Literal["it", "en"] | None
    date_style: Literal["long", "dmy", "mdy", "iso"]
    hour_cycle: Literal["h12", "h23"]
    fixed_zone_id: str | None = Field(max_length=255, pattern=r"^[A-Za-z0-9._+/-]+$")

    @field_validator("fixed_zone_id")
    @classmethod
    def named_zone(cls, value: str | None) -> str | None:
        if value is not None:
            validate_iana_timezone(value)
        return value


class AccountSettingsView(BaseModel):
    model_config = ConfigDict(extra="forbid")
    account_ref: UUID
    registered_at: datetime
    email: str | None
    display_name: str | None
    picture_url: str | None
    preferences: DisplayPreferences


class SessionSummary(BaseModel):
    current: bool
    authenticated_at: datetime
    last_activity_at: datetime
    expires_at: datetime


class SessionInventory(BaseModel):
    sessions: list[SessionSummary]


class AccountSettingsService:
    def __init__(self, factory: async_sessionmaker[AsyncSession]) -> None:
        self._factory = factory

    async def sessions(self, principal: Principal, idle_seconds: int) -> SessionInventory:
        now = datetime.now(UTC)
        async with self._factory() as db, db.begin():
            rows = await db.execute(
                select(
                    AuthSessionRow.auth_session_ref == principal.auth_session_ref,
                    AuthSessionRow.authenticated_at,
                    AuthSessionRow.last_user_activity_at,
                    AuthSessionRow.expires_at,
                )
                .where(
                    AuthSessionRow.account_ref == principal.account_ref,
                    AuthSessionRow.revoked_at.is_(None),
                    AuthSessionRow.expires_at > now,
                    AuthSessionRow.last_user_activity_at > now - timedelta(seconds=idle_seconds),
                )
                .order_by(
                    (AuthSessionRow.auth_session_ref == principal.auth_session_ref).desc(),
                    AuthSessionRow.last_user_activity_at.desc(),
                )
            )
            return SessionInventory(
                sessions=[
                    SessionSummary(
                        current=current,
                        authenticated_at=start,
                        last_activity_at=active,
                        expires_at=min(end, active + timedelta(seconds=idle_seconds)),
                    )
                    for current, start, active, end in rows
                ]
            )

    async def revoke_others(self, principal: Principal, idle_seconds: int) -> bool:
        ref = principal.account_ref
        async with self._factory() as db, db.begin():
            await db.execute(select(func.dante.acquire_account_security_lock(ref)))
            now = datetime.now(UTC)
            active = (
                AuthSessionRow.account_ref == ref,
                AuthSessionRow.revoked_at.is_(None),
                AuthSessionRow.expires_at > now,
                AuthSessionRow.last_user_activity_at > now - timedelta(seconds=idle_seconds),
            )
            # A competing logout must not let a revoked session evict the survivor.
            current = await db.scalar(
                select(AuthSessionRow.auth_session_ref)
                .where(*active, AuthSessionRow.auth_session_ref == principal.auth_session_ref)
                .with_for_update()
            )
            if current is None:
                return False
            await db.execute(
                update(AuthSessionRow)
                .where(*active, AuthSessionRow.auth_session_ref != current)
                .values(revoked_at=now, revocation_reason_code="logout")
            )
            return True

    async def read(self, principal: Principal) -> AccountSettingsView:
        ref = principal.account_ref
        async with self._factory() as db, db.begin():
            registered_at = (
                await db.execute(select(AccountRow.created_at).where(AccountRow.account_ref == ref))
            ).scalar_one()
            email = await db.scalar(
                select(EmailIdentityRow.address)
                .where(
                    EmailIdentityRow.account_ref == ref, EmailIdentityRow.verified_at.is_not(None)
                )
                .order_by(EmailIdentityRow.verified_at, EmailIdentityRow.email_identity_ref)
                .limit(1)
            )
            profile = (
                await db.execute(
                    select(
                        AccountProfileRow.alias,
                        AccountProfileRow.given_name,
                        AccountProfileRow.picture_url,
                    ).where(AccountProfileRow.account_ref == ref)
                )
            ).one_or_none()
            ctx = await db.get(Context, ref)
            return AccountSettingsView(
                account_ref=ref,
                registered_at=registered_at,
                email=email,
                display_name=(profile.alias or profile.given_name) if profile else None,
                picture_url=profile.picture_url if profile else None,
                preferences=DisplayPreferences.model_validate(
                    {
                        "revision": (ctx.preferences_revision or 0) if ctx else 0,
                        "ui_locale": ctx.ui_locale if ctx else None,
                        "date_style": (ctx.date_style or "long") if ctx else "long",
                        "hour_cycle": (ctx.hour_cycle or "h23") if ctx else "h23",
                        "fixed_zone_id": ctx.fixed_zone_id if ctx else None,
                    }
                ),
            )

    async def save(self, principal: Principal, prefs: DisplayPreferences) -> bool:
        ref = principal.account_ref
        async with self._factory() as db, db.begin():
            if prefs.revision == 0 and await db.get(Context, ref) is None:
                # The existing context owner handles the first-use race with Home.
                await db.execute(
                    text(
                        "SELECT account_ref FROM dante.ensure_account_application_context(:ref,:person)"
                    ),
                    {"ref": ref, "person": new_native_ref()},
                )
            changed = await db.scalar(
                update(Context)
                .where(
                    Context.account_ref == ref,
                    Context.preferences_revision == (prefs.revision or None),
                )
                .values(
                    ui_locale=prefs.ui_locale,
                    date_style=prefs.date_style,
                    hour_cycle=prefs.hour_cycle,
                    preferences_revision=prefs.revision + 1,
                    timezone_mode="fixed" if prefs.fixed_zone_id else "follow_device",
                    fixed_zone_id=prefs.fixed_zone_id,
                )
                .returning(Context.account_ref)
            )
            return changed is not None
