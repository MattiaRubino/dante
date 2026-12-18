"""Account-private profile. Provider import, first Home claim and edits are independent."""

import re
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import delete, func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.auth.contracts import Principal
from dante.platform.database.mappings.auth import AccountProfileBootstrapRow, AccountProfileRow

_NAME = r"^[^\x00-\x1f\x7f]*$"
_PHOTO = r"^https://lh[0-9]+[.]googleusercontent[.]com/[^\s\x00-\x1f\x7f]+$"
ProfileText = Annotated[str, Field(min_length=1, max_length=128, pattern=_NAME)]
Measure = Annotated[float, Field(strict=True, gt=0, lt=10000, allow_inf_nan=False)]
Sex = Literal["male", "female", "other", "undisclosed"]


class ProfileFields(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, from_attributes=True)

    family_name: ProfileText | None
    alias: ProfileText | None
    birth_date: date | None
    sex: Sex | None
    nationality: ProfileText | None
    residence_country: ProfileText | None
    city: ProfileText | None
    occupation: ProfileText | None
    languages: str | None = Field(min_length=1, max_length=256, pattern=_NAME)
    height_cm: Measure | None
    weight_kg: Measure | None
    revision: int = Field(strict=True, ge=0)


class ProfileUpdate(ProfileFields):
    """Replace editable fields together, never accepting a provider photo or account ID."""

    given_name: ProfileText

    @field_validator("birth_date", mode="before")
    @classmethod
    def civil_date(cls, value: object) -> object:
        if value is not None and (
            not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)
        ):
            raise ValueError("Expected a civil date")
        return value

    @field_validator("birth_date")
    @classmethod
    def not_future(cls, value: date | None) -> date | None:
        if value is not None and value > datetime.now(UTC).date():
            raise ValueError("Birth date is in the future")
        return value

    @field_validator("height_cm", "weight_kg")
    @classmethod
    def precision(cls, value: float | None) -> float | None:
        if value is not None and Decimal(str(value)) % Decimal("0.01"):
            raise ValueError("At most two decimal places")
        return value


class CurrentProfile(ProfileFields):
    given_name: ProfileText | None
    picture_url: str | None = Field(max_length=2048, pattern=_PHOTO)


class FirstProfileOffer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    show: bool
    given_name: ProfileText | None
    family_name: ProfileText | None
    picture_url: str | None = Field(default=None, max_length=2048, pattern=_PHOTO)
    revision: int = Field(default=0, ge=0)


def _imported_name(value: str | None) -> str | None:
    name = (value or "").strip()
    return name if 0 < len(name) <= 128 and re.fullmatch(_NAME, name) else None


def _photo(value: str | None) -> str | None:
    if value and len(value) <= 2048 and re.fullmatch(_PHOTO, value):
        return value
    return None


async def import_google_profile(
    db: AsyncSession,
    *,
    account_ref: UUID,
    given_name: str | None,
    family_name: str | None,
    picture_url: str | None,
) -> None:
    """Only invoked inside the verified new-account transaction."""
    await db.execute(
        insert(AccountProfileRow).values(
            account_ref=account_ref,
            given_name=_imported_name(given_name),
            family_name=_imported_name(family_name),
            picture_url=_photo(picture_url),
            revision=0,
        )
    )


class FirstProfileService:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def offer_profile(self, principal: Principal) -> FirstProfileOffer:
        ref = principal.account_ref
        async with self._session_factory() as db, db.begin():
            # No write on repeat visits. A concurrent first visit is decided by PostgreSQL.
            row = await db.get(AccountProfileRow, ref)
            if row is not None and row.offered_at is not None:
                return FirstProfileOffer(show=False, given_name=None, family_name=None)
            claimed = await db.scalar(
                insert(AccountProfileRow)
                .values(account_ref=ref, offered_at=func.now(), revision=0)
                .on_conflict_do_update(
                    index_elements=[AccountProfileRow.account_ref],
                    set_={"offered_at": func.now()},
                    where=AccountProfileRow.offered_at.is_(None),
                )
                .returning(AccountProfileRow)
                .execution_options(populate_existing=True)
            )
            if claimed is None:
                return FirstProfileOffer(show=False, given_name=None, family_name=None)
            # Consume any legacy hints in the same transaction. Never reimport on login.
            hints = await db.scalar(
                delete(AccountProfileBootstrapRow)
                .where(AccountProfileBootstrapRow.account_ref == ref)
                .returning(AccountProfileBootstrapRow)
            )
            if hints is not None and hints.expires_at > datetime.now(UTC) and row is None:
                if hints.source_provider_code == "google":
                    claimed.given_name = _imported_name(hints.given_name)
                    claimed.family_name = _imported_name(hints.family_name)
                    claimed.picture_url = _photo(hints.picture_url)
                else:
                    return FirstProfileOffer(
                        show=True,
                        given_name=_imported_name(hints.given_name),
                        family_name=_imported_name(hints.family_name),
                    )
            return FirstProfileOffer(
                show=True,
                given_name=claimed.given_name,
                family_name=claimed.family_name,
                picture_url=claimed.picture_url,
                revision=claimed.revision,
            )

    async def current_profile(self, principal: Principal) -> CurrentProfile | None:
        async with self._session_factory() as db, db.begin():
            row = await db.get(AccountProfileRow, principal.account_ref)
            return CurrentProfile.model_validate(row) if row is not None else None

    async def save_profile(self, principal: Principal, payload: ProfileUpdate) -> bool:
        async with self._session_factory() as db, db.begin():
            row = await db.get(AccountProfileRow, principal.account_ref, with_for_update=True)
            if row is None or row.offered_at is None or row.revision != payload.revision:
                return False
            now = datetime.now(UTC)
            for key, value in payload.model_dump(exclude={"revision"}).items():
                if key in ("height_cm", "weight_kg"):
                    value = Decimal(str(value)) if value is not None else None
                    if getattr(row, key) != value:
                        stamp = "height_reported_at" if key == "height_cm" else "weight_reported_at"
                        setattr(row, stamp, now if value is not None else None)
                setattr(row, key, value)
            row.revision += 1
            row.saved_at = max(now, row.offered_at)
            return True
