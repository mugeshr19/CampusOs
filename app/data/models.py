from __future__ import annotations

from datetime import date, datetime, time
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _blank_to_none(value: Any) -> Any:
    """CSV cells for optional fields arrive as empty strings; store them as None."""
    if isinstance(value, str) and value.strip() == "":
        return None
    return value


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


class AttendanceStatus(str, Enum):
    PRESENT = "present"
    ABSENT = "absent"
    LATE = "late"
    EXCUSED = "excused"


class AttendanceRecord(_Strict):
    course_code: str = Field(min_length=1)
    session_date: date
    status: AttendanceStatus


class CalendarCategory(str, Enum):
    EXAM = "exam"
    HOLIDAY = "holiday"
    EVENT = "event"
    DEADLINE = "deadline"


class CalendarEvent(_Strict):
    title: str = Field(min_length=1)
    event_date: date
    end_date: date | None = None
    category: CalendarCategory
    course_code: str | None = None

    @field_validator("end_date", "course_code", mode="before")
    @classmethod
    def _optional_blank_is_none(cls, value: Any) -> Any:
        return _blank_to_none(value)

    @model_validator(mode="after")
    def _end_not_before_start(self) -> "CalendarEvent":
        if self.end_date is not None and self.end_date < self.event_date:
            raise ValueError("end_date cannot be before event_date")
        return self