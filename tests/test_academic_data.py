import asyncio
from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import settings
from app.data.attendance import summarize_attendance
from app.data.models import (
    AttendanceRecord,
    AttendanceStatus,
    CalendarCategory,
    CalendarEvent,
)
from app.data.postgres import PostgresDataSource
from app.data.seed import load_table, seed

SEED_DIR = Path(__file__).resolve().parents[1] / "data" / "seed"


def _record(status: AttendanceStatus, day: int = 1) -> AttendanceRecord:
    return AttendanceRecord(course_code="CS601", session_date=date(2026, 11, day), status=status)


# --- pure logic, no database ---

def test_attendance_summary_counts_excused_separately():
    records = [
        _record(AttendanceStatus.PRESENT, 1),
        _record(AttendanceStatus.PRESENT, 2),
        _record(AttendanceStatus.PRESENT, 3),
        _record(AttendanceStatus.LATE, 4),
        _record(AttendanceStatus.ABSENT, 5),
        _record(AttendanceStatus.EXCUSED, 6),
    ]
    (summary,) = summarize_attendance(records)

    assert summary.total_sessions == 6
    assert summary.excused == 1
    assert summary.attended == 4          # 3 present + 1 late
    assert summary.percentage == 80.0     # 4 of 5 counted sessions


def test_attendance_summary_all_excused_has_no_percentage():
    records = [_record(AttendanceStatus.EXCUSED, 1), _record(AttendanceStatus.EXCUSED, 2)]
    (summary,) = summarize_attendance(records)
    assert summary.percentage is None


def test_calendar_end_before_start_rejected():
    with pytest.raises(ValidationError):
        CalendarEvent(
            title="Bad range",
            event_date=date(2026, 12, 10),
            end_date=date(2026, 12, 9),
            category=CalendarCategory.EVENT,
        )


def test_calendar_blank_optional_fields_become_none():
    event = CalendarEvent.model_validate({
        "title": "Holiday",
        "event_date": "2026-12-25",
        "end_date": "",
        "category": "holiday",
        "course_code": "",
    })
    assert event.end_date is None
    assert event.course_code is None


def test_new_seed_files_validate():
    assert len(load_table(SEED_DIR, "attendance")) == 22
    assert len(load_table(SEED_DIR, "calendar")) == 6


# --- database ---

@pytest.fixture
def seeded_db():
    asyncio.run(seed(SEED_DIR, settings.database_url))


def _run_query(coro_factory):
    async def scenario():
        source = PostgresDataSource(settings.database_url)
        await source.connect()
        try:
            return await coro_factory(source)
        finally:
            await source.close()

    return asyncio.run(scenario())


def test_attendance_summary_from_database(seeded_db):
    records = _run_query(lambda s: s.get_attendance("CS601"))
    (summary,) = summarize_attendance(records)

    assert summary.total_sessions == 8
    assert summary.excused == 1
    assert summary.percentage == 85.7   # 6 of 7 counted sessions


def test_exam_calendar_filter(seeded_db):
    exams = _run_query(lambda s: s.get_calendar(category=CalendarCategory.EXAM))
    assert [e.title for e in exams] == [
        "Operating Systems internal exam",
        "Database Management internal exam",
        "Semester-end exams begin",
    ]


def test_calendar_date_range_filter(seeded_db):
    events = _run_query(lambda s: s.get_calendar(
        start=date(2026, 12, 14), end=date(2026, 12, 20)
    ))
    assert [e.event_date for e in events] == [
        date(2026, 12, 15),
        date(2026, 12, 16),
        date(2026, 12, 18),
    ]