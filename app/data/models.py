from __future__ import annotations

from datetime import datetime, time
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AssignmentStatus(str, Enum):
    PENDING = "pending"
    SUBMITTED = "submitted"


class Course(_Strict):
    code: str = Field(min_length=1, max_length=20)
    name: str = Field(min_length=1)
    instructor: str = Field(min_length=1)


class TimetableEntry(_Strict):
    course_code: str = Field(min_length=1)
    day_of_week: int = Field(ge=0, le=6, description="0 = Monday ... 6 = Sunday")
    start_time: time
    end_time: time
    room: str = Field(min_length=1)

    @model_validator(mode="after")
    def _end_after_start(self) -> "TimetableEntry":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class Assignment(_Strict):
    id: str = Field(min_length=1)
    course_code: str = Field(min_length=1)
    title: str = Field(min_length=1)
    due_at: datetime
    status: AssignmentStatus = AssignmentStatus.PENDING

    @field_validator("due_at")
    @classmethod
    def _must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("due_at must include a timezone offset, e.g. +05:30")
        return value