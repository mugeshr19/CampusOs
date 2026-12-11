from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import asyncpg

from app.data.models import (
    Assignment,
    AssignmentStatus,
    AttendanceRecord,
    CalendarCategory,
    CalendarEvent,
    Course,
    TimetableEntry,
)

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


class PostgresDataSource:
    def __init__(self, dsn: str) -> None:
        self._dsn = dsn
        self._pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        self._pool = await asyncpg.create_pool(self._dsn, min_size=1, max_size=10)

    async def close(self) -> None:
        if self._pool is not None:
            await self._pool.close()
            self._pool = None

    @property
    def pool(self) -> asyncpg.Pool:
        if self._pool is None:
            raise RuntimeError("call connect() before using the data source")
        return self._pool

    async def init_schema(self) -> None:
        # Safe to run repeatedly: every statement uses IF NOT EXISTS.
        await self.pool.execute(SCHEMA_PATH.read_text(encoding="utf-8"))

    async def get_course(self, code: str) -> Course | None:
        row = await self.pool.fetchrow(
            "SELECT code, name, instructor FROM courses WHERE code = $1",
            code,
        )
        return Course(**dict(row)) if row else None

    async def get_timetable(self, day: date) -> list[TimetableEntry]:
        rows = await self.pool.fetch(
            """
            SELECT course_code, day_of_week, start_time, end_time, room
            FROM timetable_entries
            WHERE day_of_week = $1
            ORDER BY start_time
            """,
            day.weekday(),  # Monday = 0, matching the schema
        )
        return [TimetableEntry(**dict(r)) for r in rows]

    async def list_assignments(
        self,
        *,
        status: AssignmentStatus | None = None,
        due_after: datetime | None = None,
        due_before: datetime | None = None,
    ) -> list[Assignment]:
        conditions: list[str] = []
        args: list[object] = []

        if status is not None:
            args.append(status.value)
            conditions.append(f"status = ${len(args)}")
        if due_after is not None:
            args.append(due_after)
            conditions.append(f"due_at >= ${len(args)}")
        if due_before is not None:
            args.append(due_before)
            conditions.append(f"due_at <= ${len(args)}")

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        rows = await self.pool.fetch(
            f"SELECT id, course_code, title, due_at, status FROM assignments {where} ORDER BY due_at",
            *args,
        )
        return [Assignment(**dict(r)) for r in rows]

    async def get_attendance(self, course_code: str | None = None) -> list[AttendanceRecord]:
        if course_code is None:
            rows = await self.pool.fetch(
                "SELECT course_code, session_date, status FROM attendance "
                "ORDER BY course_code, session_date"
            )
        else:
            rows = await self.pool.fetch(
                "SELECT course_code, session_date, status FROM attendance "
                "WHERE course_code = $1 ORDER BY session_date",
                course_code,
            )
        return [AttendanceRecord(**dict(r)) for r in rows]

    async def get_calendar(
        self,
        *,
        start: date | None = None,
        end: date | None = None,
        category: CalendarCategory | None = None,
        course_code: str | None = None,
    ) -> list[CalendarEvent]:
        conditions: list[str] = []
        args: list[object] = []

        # An event overlaps the range if it ends on/after start and begins on/before end.
        if start is not None:
            args.append(start)
            conditions.append(f"COALESCE(end_date, event_date) >= ${len(args)}")
        if end is not None:
            args.append(end)
            conditions.append(f"event_date <= ${len(args)}")
        if category is not None:
            args.append(category.value)
            conditions.append(f"category = ${len(args)}")
        if course_code is not None:
            args.append(course_code)
            conditions.append(f"course_code = ${len(args)}")

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        rows = await self.pool.fetch(
            f"SELECT title, event_date, end_date, category, course_code "
            f"FROM academic_calendar {where} ORDER BY event_date, title",
            *args,
        )
        return [CalendarEvent(**dict(r)) for r in rows]