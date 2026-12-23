"""Branch-local course references. No catalog, booking or mutation authority."""

from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Option(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    subject: UUID
    schedule: UUID
    state_ref: UUID
    series: UUID | None


class CoursePage(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    state: Literal["course_list"] = "course_list"
    day: date
    zone: str
    revision: int
    options: tuple[Option, ...] = Field(min_length=1, max_length=2)


class Review(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    state: Literal["course_review"] = "course_review"
    page: UUID
    option: Option
    day: date
    zone: str
