from __future__ import annotations

from datetime import date, datetime
from typing import Protocol

from app.data.models import Assignment, AssignmentStatus, Course, TimetableEntry


class DataSource(Protocol):
    """
    Where academic data comes from. Agents depend only on this interface,
    so PostgreSQL and Google Classroom are interchangeable.
    """

    async def get_course(self, code: str) -> Course | None: ...

    async def get_timetable(self, day: date) -> list[TimetableEntry]: ...

    async def list_assignments(
        self,
        *,
        status: AssignmentStatus | None = None,
        due_after: datetime | None = None,
        due_before: datetime | None = None,
    ) -> list[Assignment]: ...

    async def close(self) -> None: ...