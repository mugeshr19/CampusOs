from __future__ import annotations

import asyncio
from datetime import date, datetime, timezone
from typing import Any

from googleapiclient.discovery import Resource, build

from app.data.classroom_auth import get_credentials
from app.data.models import (
    Assignment,
    AssignmentStatus,
    AttendanceRecord,
    CalendarCategory,
    CalendarEvent,
    Course,
    TimetableEntry,
)
from app.data.postgres import PostgresDataSource
from app.core.config import settings


def _build_service() -> Resource:
    # cache_discovery=False avoids a noisy file-cache warning on Windows.
    return build("classroom", "v1", credentials=get_credentials(), cache_discovery=False)


def _course_code(course: dict[str, Any]) -> str:
    # Classroom has no course code field. Use the section if present, else the course ID.
    return (course.get("section") or course.get("name") or course["id"]).replace(" ", "")[:20]


def map_course(raw: dict[str, Any]) -> Course:
    return Course(
        code=_course_code(raw),
        name=raw.get("name") or raw["id"],
        instructor=raw.get("ownerId", "unknown"),
    )


def map_assignment(raw: dict[str, Any], course_code: str) -> Assignment:
    """
    Convert a Classroom coursework item into our Assignment model.
    Classroom stores the due date as {date: {year, month, day}, time: {hours, minutes}}.
    Missing due dates are mapped to the end of the day, using UTC, because the source has no time zone.
    """
    due = raw.get("dueDate")
    due_time = raw.get("dueTime", {})
    if due:
        due_at = datetime(
            due["year"], due["month"], due["day"],
            due_time.get("hours", 23), due_time.get("minutes", 59),
            tzinfo=timezone.utc,
        )
    else:
        due_at = datetime(2100, 1, 1, tzinfo=timezone.utc)  # sorts last; no deadline

    state = raw.get("state", "")
    status = AssignmentStatus.PENDING if state == "PUBLISHED" else AssignmentStatus.SUBMITTED

    return Assignment(
        id=f"classroom:{raw['id']}",
        course_code=course_code,
        title=raw["title"],
        due_at=due_at,
        status=status,
    )


class ClassroomDataSource:
    """
    Reads courses and assignments from Google Classroom.
    Timetables aren't available from Classroom, so they are delegated to PostgreSQL.
    """

    def __init__(self, timetable_source: PostgresDataSource | None = None) -> None:
        self._service: Resource | None = None
        self._timetable = timetable_source or PostgresDataSource(settings.database_url)

    async def connect(self) -> None:
        self._service = await asyncio.to_thread(_build_service)
        await self._timetable.connect()

    async def close(self) -> None:
        await self._timetable.close()

    @property
    def service(self) -> Resource:
        if self._service is None:
            raise RuntimeError("call connect() before using the data source")
        return self._service

    async def _courses_raw(self) -> list[dict[str, Any]]:
        response = await asyncio.to_thread(
            lambda: self.service.courses().list(courseStates=["ACTIVE"]).execute()
        )
        return response.get("courses", [])

    async def get_course(self, code: str) -> Course | None:
        for raw in await self._courses_raw():
            course = map_course(raw)
            if course.code == code:
                return course
        return None

    async def get_timetable(self, day: date) -> list[TimetableEntry]:
        return await self._timetable.get_timetable(day)

    async def get_attendance(self, course_code: str | None = None) -> list[AttendanceRecord]:
        return await self._timetable.get_attendance(course_code)

    async def get_calendar(
        self,
        *,
        start: date | None = None,
        end: date | None = None,
        category: CalendarCategory | None = None,
        course_code: str | None = None,
    ) -> list[CalendarEvent]:
        return await self._timetable.get_calendar(
            start=start, end=end, category=category, course_code=course_code
        )

    async def list_assignments(
        self,
        *,
        status: AssignmentStatus | None = None,
        due_after: datetime | None = None,
        due_before: datetime | None = None,
    ) -> list[Assignment]:
        assignments: list[Assignment] = []

        for raw_course in await self._courses_raw():
            course_code = _course_code(raw_course)
            response = await asyncio.to_thread(
                lambda cid=raw_course["id"]: self.service.courses()
                .courseWork()
                .list(courseId=cid)
                .execute()
            )
            for raw in response.get("courseWork", []):
                assignments.append(map_assignment(raw, course_code))

        # Apply the same filters the PostgreSQL source supports.
        if status is not None:
            assignments = [a for a in assignments if a.status is status]
        if due_after is not None:
            assignments = [a for a in assignments if a.due_at >= due_after]
        if due_before is not None:
            assignments = [a for a in assignments if a.due_at <= due_before]

        return sorted(assignments, key=lambda a: a.due_at)