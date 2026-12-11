from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Awaitable, Callable

from app.data.attendance import summarize_attendance
from app.data.base import DataSource
from app.data.models import CalendarCategory

ToolFn = Callable[..., Awaitable[Any]]


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    parameters: dict[str, dict[str, Any]]
    run: ToolFn

    def to_ollama_schema(self) -> dict[str, Any]:
        # Ollama expects plain JSON Schema. Our internal "required" marker is removed
        # from each property and collected into the top-level "required" list.
        properties = {
            name: {k: v for k, v in spec.items() if k != "required"}
            for name, spec in self.parameters.items()
        }
        required = [name for name, spec in self.parameters.items() if spec.get("required")]
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": required,
                },
            },
        }


def build_tools(source: DataSource) -> list[Tool]:
    async def get_timetable(day: str) -> list[dict[str, Any]]:
        target = _parse_day(day)
        entries = await source.get_timetable(target)
        return [
            {
                "course_code": e.course_code,
                "start": e.start_time.strftime("%H:%M"),
                "end": e.end_time.strftime("%H:%M"),
                "room": e.room,
            }
            for e in entries
        ]

    async def get_course_info(course_code: str) -> dict[str, Any] | None:
        course = await source.get_course(course_code)
        if course is None:
            return None
        return {"code": course.code, "name": course.name, "instructor": course.instructor}

    async def get_attendance(course_code: str | None = None) -> list[dict[str, Any]]:
        records = await source.get_attendance(course_code)
        return [
            {
                "course_code": s.course_code,
                "total_sessions": s.total_sessions,
                "attended": s.attended,
                "excused": s.excused,
                "percentage": s.percentage,
            }
            for s in summarize_attendance(records)
        ]

    async def get_exam_calendar(start: str | None = None, end: str | None = None) -> list[dict[str, Any]]:
        events = await source.get_calendar(
            start=_parse_date(start) if start else None,
            end=_parse_date(end) if end else None,
            category=CalendarCategory.EXAM,
        )
        return [
            {
                "title": e.title,
                "date": e.event_date.isoformat(),
                "end_date": e.end_date.isoformat() if e.end_date else None,
                "course_code": e.course_code,
            }
            for e in events
        ]

    return [
        Tool(
            name="get_timetable",
            description="Get the class timetable for one day. Use 'today', 'tomorrow', or a date as YYYY-MM-DD.",
            parameters={
                "day": {"type": "string", "description": "today, tomorrow, or YYYY-MM-DD", "required": True},
            },
            run=get_timetable,
        ),
        Tool(
            name="get_course_info",
            description="Get the name and instructor of a course by its code.",
            parameters={
                "course_code": {"type": "string", "description": "Course code, e.g. CS601", "required": True},
            },
            run=get_course_info,
        ),
        Tool(
            name="get_attendance",
            description="Get attendance percentage per course. Omit course_code for all courses.",
            parameters={
                "course_code": {"type": "string", "description": "Optional course code"},
            },
            run=get_attendance,
        ),
        Tool(
            name="get_exam_calendar",
            description="Get upcoming exams. Optional start and end dates as YYYY-MM-DD.",
            parameters={
                "start": {"type": "string", "description": "Optional start date YYYY-MM-DD"},
                "end": {"type": "string", "description": "Optional end date YYYY-MM-DD"},
            },
            run=get_exam_calendar,
        ),
    ]


def _parse_day(value: str) -> date:
    today = date.today()
    normalized = value.strip().lower()
    if normalized == "today":
        return today
    if normalized == "tomorrow":
        return today + timedelta(days=1)
    return _parse_date(value)


def _parse_date(value: str) -> date:
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError(f"invalid date '{value}', expected YYYY-MM-DD") from exc